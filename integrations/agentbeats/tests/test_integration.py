import json
from http.client import HTTPConnection
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from assessment import execute
from client import assess, main as run_client, post, result, strict_json
from prepare import LOCK
from server import AgentServer, install_kit_path

ROOT = Path('/kit')
install_kit_path(ROOT)


class Integration(TestCase):
    def start(self, **kwargs):
        server = AgentServer(('127.0.0.1', 0), ROOT, **kwargs)
        thread = Thread(target=server.serve_forever, daemon=True)
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        thread.start()
        return server.card_url

    def run_mode(self, url, mode, suite, candidate=None):
        stages = []
        receipt = assess(url, dict(participants={'candidate': candidate} if candidate else {},
                                   config=dict(mode=mode, suite=suite)), stages.append)
        self.assertEqual(receipt['kit']['revision'], LOCK['revision'])
        self.assertTrue(receipt['package_verified'])
        self.assertIn('Running the official synthetic evaluation', stages)
        return receipt

    def compare(self, receipt, command, count, size, exit_code):
        direct = execute(command, ROOT)
        original = json.loads(direct.stdout)
        observed = receipt['kit_report']
        self.assertEqual(direct.returncode, exit_code)
        self.assertEqual(receipt['kit_exit_code'], exit_code)
        self.assertEqual((observed['passed'], observed['total']), (count, size))
        self.assertEqual(observed['results'], original['results'])
        self.assertEqual(receipt['kit_report_sha256'], observed['report_sha256'])
        self.assertTrue(receipt['kit_report_verified'])

    def test_reference_and_control_keep_each_case_and_exit(self):
        green = self.start()
        reference = self.run_mode(green, 'reference', 'historical')
        self.assertEqual(reference['outcome'], 'pass')
        self.compare(reference, ['runner.py'], 29, 29, 0)
        negative = self.run_mode(green, 'negative-control', 'historical')
        self.assertEqual(negative['outcome'], 'control-detected')
        self.compare(negative, ['runner.py', '--negative-control', 'receipt-renewal'], 14, 29, 1)

    def test_reference_purple_through_a2a_matches_community(self):
        purple = self.start(purple=True)
        green = self.start(candidate_url=purple)
        reference = self.run_mode(green, 'reference-a2a', 'community', purple)
        self.assertEqual(reference['origin'], 'internal')
        self.compare(reference, ['community_runner.py'], 34, 34, 0)

    def test_amber_request_uses_configured_proxy_and_yields_one_json_artifact(self):
        purple = self.start(purple=True)
        proxy = 'http://amber-proxy.invalid/candidate'
        green = self.start(candidate_url=proxy, gateway=True)
        from client import candidate_step

        def forward(url, data):
            self.assertEqual(url, proxy)
            return candidate_step(purple, data)

        # The gateway v0.3 advertises its loopback proxy address in the JSON
        # request. Amber binds a separate reachable route in the green agent.
        payload = {'kind': 'text', 'text': json.dumps(dict(
            participants={'candidate': 'http://127.0.0.1:20010/candidate'},
            config=dict(mode='reference-a2a', suite='community', shard_index=0, num_shards=1)))}
        with patch('server.candidate_step', side_effect=forward) as outbound:
            ident, response = post(green, payload, stream=True, timeout=15)
            with response:
                updates = [result(strict_json(line[6:]), ident) for line in response
                           if line.startswith(b'data: ')]
        self.assertGreater(outbound.call_count, 34)
        pending, *_, evidence, done = updates
        self.assertEqual(pending['status']['state'], 'submitted')
        self.assertEqual(evidence['kind'], 'artifact-update')
        self.assertEqual(evidence['artifact']['name'], 'assessment.json')
        part, = evidence['artifact']['parts']
        self.assertEqual(part['kind'], 'data')
        self.assertEqual(part['data']['task_id'], pending['id'])
        self.assertEqual(done['taskId'], pending['id'])
        self.assertTrue(done['final'])
        self.assertEqual(done['status']['state'], 'completed')
        self.compare(part['data'], ['community_runner.py'], 34, 34, 0)

    def test_http11_chunked_assessment_matches_amber_framing(self):
        url = urlsplit(self.start())
        payload = json.dumps({
            'jsonrpc': '2.0', 'id': 'chunked',
            'method': 'message/send', 'params': {'message': {
                'kind': 'message', 'role': 'user', 'messageId': 'm1',
                'parts': [{'kind': 'data', 'data': {'participants': {},
                                                   'config': {'mode': 'reference', 'suite': 'historical'}}}],
            }},
        }).encode()
        connection = HTTPConnection(url.hostname, url.port, timeout=12)
        self.addCleanup(connection.close)
        connection.request('POST', '/', iter((payload[:30], payload[30:])),
                           {'Content-Type': 'application/json'}, encode_chunked=True)
        response = connection.getresponse()
        self.assertEqual(response.status, 200)
        task = result(strict_json(response.read()), 'chunked')
        receipt = task['artifacts'][0]['parts'][0]['data']
        self.compare(receipt, ['runner.py'], 29, 29, 0)

    def test_client_failure_prints_transport_receipt_without_a_kit_score(self):
        with (patch('sys.argv', ['client.py', 'http://green.invalid']),
              patch('client.assess', side_effect=TimeoutError) as transport,
              redirect_stdout(StringIO()) as stdout):
            self.assertEqual(run_client(), 2)
        transport.assert_called_once()
        receipt = json.loads(stdout.getvalue())
        self.assertEqual(receipt['schema'], 'arquia.agentbeats.transport/1')
        self.assertEqual(receipt['expected_kit']['revision'], LOCK['revision'])
        self.assertEqual(receipt['outcome'], 'evaluator-unconfirmed')
        self.assertNotIn('kit_report', receipt)

    def test_temporal_reference_uses_temporal_runner_and_keeps_its_output(self):
        green = self.start()
        receipt = self.run_mode(green, 'reference', 'temporal')
        direct = execute(['temporal_runner.py'], ROOT)
        self.assertEqual(direct.returncode, 0)
        self.assertEqual(receipt['kit_report'], json.loads(direct.stdout))
        self.assertEqual(receipt['kit_report']['passed'], 3)

    def test_transport_failure_remains_inconclusive(self):
        purple = self.start(purple=True)
        green = self.start(candidate_url=purple)
        with patch('server.candidate_step', side_effect=TimeoutError) as attempt:
            receipt = self.run_mode(green, 'external', 'community', purple)
        self.assertEqual(attempt.call_count, 1)
        self.assertEqual(receipt['origin'], 'external-declared')
        self.assertEqual(receipt['outcome'], 'inconclusive')
        self.assertEqual(receipt['kit_report']['metrics']['inconclusive_cases'], 34)
        self.assertEqual(receipt['kit_exit_code'], 1)

    def test_execution_error_has_no_score(self):
        green = self.start()
        with patch('assessment.execute', side_effect=OSError('instrument unavailable')):
            receipt = assess(green, dict(participants={}, config={'mode': 'reference'}))
        self.assertEqual(receipt['outcome'], 'execution-error')
        self.assertNotIn('kit_exit_code', receipt)

    def test_message_send_and_candidate_allowlist(self):
        url = self.start(candidate_url='http://candidate.invalid')
        payload = {'kind': 'data', 'data': dict(participants={}, config={'mode': 'reference'})}
        ident, response = post(url, payload, timeout=15)
        with response:
            task = result(strict_json(response.read()), ident)
        self.assertEqual(task['kind'], 'task')
        self.assertEqual(task['status']['state'], 'completed')
        payload['data'] = dict(participants={'candidate': 'http://wrong.invalid'}, config={})
        ident, response = post(url, payload)
        with response:
            error = strict_json(response.read())
        self.assertEqual(error['id'], ident)
        self.assertEqual(error['error']['code'], -32602)
