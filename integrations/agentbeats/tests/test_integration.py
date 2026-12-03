import json
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from assessment import execute
from client import assess, post, result, strict_json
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
