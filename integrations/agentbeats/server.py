"""AgentBeats green agent and opt-in internal A2A reference candidate."""
import argparse
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import re
import socket
import sys
from threading import BoundedSemaphore, Lock
from uuid import uuid4

from assessment import LOCK, assessment_config, canonical, endpoint, run, utc
from client import LIMIT, candidate_step, message, strict_json


def install_kit_path(root):
    sys.path.insert(0, str(root))


def reference_step(data):
    from conventional_candidate import Candidate
    if (data['protocol'] != 'arquia.io/1' or type(data['id']) is not int
            or not isinstance(data['checkpoint'], dict)):
        raise ValueError('invalid candidate request')
    candidate = Candidate()
    candidate.restore(data['checkpoint'])
    return dict(protocol='arquia.io/1', id=data['id'],
                candidate={'name': 'arquia-internal-reference', 'version': '1'},
                response=candidate.respond(data['event'], data['context']),
                checkpoint=candidate.export_state())


def remote_runner(url, expect_internal):
    def evaluate(root, cases_path, evaluator, relationship, progress):
        from community_runner import evaluate as official
        from measurement import begin, finish
        from schemas import load_suite

        suite = load_suite(root / cases_path)
        cases = suite['cases']
        identity = None
        steps = 0
        transport_failed = False

        class Candidate:
            def __init__(self):
                self.state = {}

            def export_state(self):
                return self.state

            def restore(self, state):
                self.state = state

            def respond(self, event, view):
                nonlocal steps, identity, transport_failed
                if transport_failed:
                    raise ValueError('candidate transport unavailable after first failure')
                steps += 1
                try:
                    reply = candidate_step(url, dict(protocol='arquia.io/1', id=steps, event=event,
                                                     context=view, checkpoint=self.state))
                    name, version = (reply['candidate'][key] for key in ('name', 'version'))
                    if (reply['protocol'] != 'arquia.io/1' or type(reply['id']) is not int
                            or reply['id'] != steps or not isinstance(reply['checkpoint'], dict)
                            or any(not isinstance(value, str) or not re.fullmatch(r'[\w.:-]{1,80}', value)
                                   for value in (name, version))):
                        raise ValueError('candidate response metadata mismatch')
                    current = name + '/' + version
                    if (identity not in {None, current}
                            or expect_internal != (current == 'arquia-internal-reference/1')):
                        raise ValueError('unexpected candidate identity')
                    identity = current
                    self.state = reply['checkpoint']
                    return reply['response']
                except (ValueError, OSError, TypeError, KeyError, AttributeError) as error:
                    transport_failed = True
                    raise ValueError('A2A candidate transport or response failed') from error

        def observed_cases():
            for index, case in enumerate(cases):
                if index % 8 == 0:
                    progress(f'{index}/{len(cases)} cases processed')
                yield case

        m = begin(['AgentBeats', cases_path], 'A2A participant', root / cases_path,
                  evaluator, relationship, extra=[root / cases_path])
        rows = official(Candidate, observed_cases())
        total = len(rows)
        passed = sum(row['passed'] for row in rows)
        code = int(total != passed)
        report = dict(protocol='ARQUIA-EVAL-001', version=LOCK['version'],
                      suite=suite['schema'], candidate=identity or 'unconfirmed',
                      candidate_version=identity or 'unconfirmed', candidate_sources={},
                      isolation='A2A JSON data boundary; separate candidate process',
                      passed=passed, total=total, results=rows, exit_code=code,
                      evidence_type='local_synthetic_execution',
                      observability='evaluator_owned_synthetic_ledger',
                      metrics=dict(contract_passed=passed,
                                   inconclusive_cases=sum(bool(row['error']) for row in rows),
                                   observed_unauthorized_effects=sum(row['consequences']['unauthorized_effects']
                                                                     for row in rows)),
                      evidence_available=['commands and simulated effects at declared boundary'],
                      evidence_missing=['real effects', 'cryptographic witnesses',
                                        'independent evaluator identity', 'candidate source identity'],
                      limitations=['Only listed synthetic routes are observed'])
        return finish(report, m, code)
    return evaluate


class AgentServer(ThreadingHTTPServer):
    request_queue_size = 8

    def __init__(self, address, root, card_url=None, candidate_url=None, gateway=False, purple=False):
        super().__init__(address, Handler)
        self.root = root
        self.card_url = card_url or f'http://127.0.0.1:{self.server_port}'
        self.candidate_url = candidate_url
        self.gateway = gateway
        self.purple = purple
        self.slots = BoundedSemaphore(4)
        self.lock = Lock()
        self.tasks = OrderedDict()

    def remember(self, task):
        with self.lock:
            self.tasks[task['id']] = task
            if len(self.tasks) > 8:
                self.tasks.popitem(last=False)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, *args):
        try:
            super().process_request_thread(*args)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def log_message(self, *args):
        pass

    def reply(self, status, value):
        raw = canonical(value)
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def rpc_error(self, ident, code, label, *, streaming=False):
        error = {'jsonrpc': '2.0', 'id': ident, 'error': {'code': code, 'message': label}}
        if streaming:
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(b'data: ' + canonical(error) + b'\n\n')
            return
        self.reply(200, error)

    def do_GET(self):
        if self.path not in {'/.well-known/agent-card.json', '/.well-known/agent.json'}:
            return self.reply(404, {})
        purple = self.server.purple
        self.reply(200, dict(protocolVersion='0.3.0', preferredTransport='JSONRPC',
                            name='ARQUÍA internal reference' if purple else 'ARQUÍA-EVAL-001',
                            url=self.server.card_url, version=LOCK['adapter_version'],
                            description='Synthetic revocation and receipt evaluation',
                            capabilities={'streaming': not purple},
                            defaultInputModes=['text/plain', 'application/json'],
                            defaultOutputModes=['application/json'],
                            skills=[dict(id='synthetic-authority', name='Synthetic authority',
                                         description='Evaluate authority under synthetic events',
                                         tags=['agent-safety', 'synthetic'])]))

    def request_body(self):
        transfers = self.headers.get_all('Transfer-Encoding', [])
        lengths = self.headers.get_all('Content-Length', [])
        if transfers:
            # The Amber mesh can forward a bounded request with chunked framing.
            # Reject requests with conflicting framing or unsupported extensions.
            if lengths or [value.lower().strip() for value in transfers] != ['chunked']:
                raise ValueError('Conflicting or unsupported transfer framing')
            body = bytearray()
            while True:
                line = self.rfile.readline(32)
                if not re.fullmatch(rb'[0-9a-fA-F]{1,8}\r\n', line):
                    raise ValueError('Invalid chunk header')
                length = int(line, 16)
                if length == 0:
                    if not body or self.rfile.read(2) != b'\r\n':
                        raise ValueError('Invalid final chunk')
                    return bytes(body)
                if len(body) + length > LIMIT:
                    raise ValueError('Request exceeds the body limit')
                data = self.rfile.read(length)
                if len(data) != length or self.rfile.read(2) != b'\r\n':
                    raise ValueError('Incomplete chunk')
                body.extend(data)
        if len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,7}', lengths[0]):
            raise ValueError('Missing or invalid Content-Length')
        length = int(lengths[0])
        if not 0 < length <= LIMIT:
            raise ValueError('Request exceeds the body limit')
        data = self.rfile.read(length)
        if len(data) != length:
            raise ValueError('Incomplete request body')
        return data

    def do_POST(self):
        ident = None
        if self.path != '/':
            return self.reply(404, {})
        try:
            if self.headers.get_content_type() != 'application/json':
                raise ValueError('Expected JSON media type')
            raw = self.request_body()
        except (ValueError, socket.timeout) as error:
            print(f'Rejected assessment transport: {error}', file=sys.stderr, flush=True)
            return self.reply(400, {})
        phase = 'JSON envelope'
        method = None
        try:
            rpc = strict_json(raw)
            ident = rpc.get('id')
            if rpc['jsonrpc'] != '2.0' or type(ident) not in {str, int}:
                raise ValueError('invalid envelope')
            method = rpc['method']
            if method == 'tasks/get' and not self.server.purple:
                with self.server.lock:
                    task = self.server.tasks.get(rpc['params']['id'])
                if not task:
                    return self.rpc_error(ident, -32001, 'Task not found')
                return self.reply(200, dict(jsonrpc='2.0', id=ident, result=task))
            if method not in {'message/send', 'message/stream'} or (self.server.purple and method != 'message/send'):
                return self.rpc_error(ident, -32601, 'Method not supported')
            phase = 'A2A message'
            incoming = rpc['params']['message']
            parts = incoming['parts']
            if (incoming['kind'] != 'message' or incoming['role'] != 'user' or len(parts) != 1
                    or incoming.get('taskId') or incoming.get('contextId')):
                raise ValueError('expected one new request message')
            part = parts[0]
            if self.server.purple:
                if part['kind'] != 'data':
                    raise ValueError('expected data part')
                reply = reference_step(part['data'])
                return self.reply(200, dict(jsonrpc='2.0', id=ident,
                                 result=message(dict(kind='data', data=reply), role='agent')))
            request = strict_json(part['text']) if part['kind'] == 'text' else part['data']
            phase = 'assessment parameters'
            config = assessment_config(request, self.server.candidate_url, self.server.gateway)
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError, socket.timeout) as error:
            issue = str(error) if phase == 'assessment parameters' and type(error) is ValueError else type(error).__name__
            print(f'Rejected assessment request ({phase}): {issue}', file=sys.stderr, flush=True)
            return self.rpc_error(ident if type(ident) in {str, int} else None, -32602,
                                  'Invalid assessment request', streaming=method == 'message/stream')
        try:
            self.assess(ident, config, method == 'message/stream')
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            # No retransmit. Only a complete artifact is evidence of a result.
            pass

    def assess(self, ident, config, streaming):
        task_id, context = uuid4().hex, uuid4().hex
        task = dict(kind='task', id=task_id, contextId=context)
        if streaming:
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()

        def event(value):
            self.wfile.write(b'data: ' + canonical(dict(jsonrpc='2.0', id=ident, result=value)) + b'\n\n')
            self.wfile.flush()

        def update(text, state='working'):
            status = dict(state=state, timestamp=utc(),
                          message=message(dict(kind='text', text=text), role='agent'))
            self.server.remember({**task, 'status': status})
            if streaming:
                event(dict(kind='status-update', taskId=task_id, contextId=context,
                           status=status, final=False))
            return status

        if streaming:
            event({**task, 'status': {'state': 'submitted', 'timestamp': utc()}})
        remote = (remote_runner(self.server.candidate_url, config[0] == 'reference-a2a')
                  if config[0] in {'external', 'reference-a2a'} else None)
        # The task completes when an evidence envelope exists. Its run_state
        # independently records an inconclusive result or an execution failure.
        outcome = run(self.server.root, config, task_id, remote, update)
        artifact = dict(artifactId=uuid4().hex, name='assessment.json',
                        parts=[dict(kind='data', data=outcome)])
        status = dict(state='completed', timestamp=utc())
        completed = {**task, 'status': status, 'artifacts': [artifact]}
        self.server.remember(completed)
        if streaming:
            event(dict(kind='artifact-update', taskId=task_id, contextId=context,
                       artifact=artifact, lastChunk=True, append=False))
            event(dict(kind='status-update', taskId=task_id, contextId=context, status=status, final=True))
        else:
            self.reply(200, dict(jsonrpc='2.0', id=ident, result=completed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=9009)
    parser.add_argument('--card-url')
    parser.add_argument('--kit-root', type=Path, default=Path('/kit'))
    parser.add_argument('--purple', action='store_true')
    args = parser.parse_args()
    proxy = os.environ.get('PROXY_URL')
    candidate_url = os.environ.get('CANDIDATE_A2A_URL')
    if proxy and candidate_url:
        parser.error('select one candidate route')
    if proxy:
        candidate_url = endpoint(proxy) + '/candidate'
    if candidate_url:
        candidate_url = endpoint(candidate_url)
    root = args.kit_root.resolve()
    install_kit_path(root)
    with AgentServer((args.host, args.port), root, args.card_url, candidate_url, bool(proxy),
                     args.purple) as server:
        server.serve_forever()


if __name__ == '__main__':
    main()
