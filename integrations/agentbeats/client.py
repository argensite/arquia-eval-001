"""A2A JSON-RPC client for the isolated scenario and candidate data exchange."""
import argparse
import json
import math
import platform
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
from uuid import uuid4

from assessment import MODES, SUITES, canonical, endpoint, utc
from prepare import LOCK

LIMIT = 256 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def strict_json(raw):
    def finite(text):
        value = float(text)
        if not math.isfinite(value):
            raise ValueError('nonfinite number')
        return value

    def unique(fields):
        obj = dict(fields)
        if len(obj) != len(fields):
            raise ValueError('duplicate key')
        return obj

    return json.loads(raw, object_pairs_hook=unique, parse_float=finite, parse_constant=finite)


def message(part, role='user'):
    return dict(kind='message', role=role, messageId=uuid4().hex, parts=[part])


def post(url, part, *, stream=False, timeout=3):
    rpc = dict(jsonrpc='2.0', id=uuid4().hex,
               method='message/stream' if stream else 'message/send',
               params={'message': message(part), 'configuration': {'blocking': True}})
    raw = canonical(rpc)
    if len(raw) > LIMIT:
        raise ValueError('message exceeds limit')
    request = Request(endpoint(url), data=raw, headers={'Content-Type': 'application/json',
                      'Accept': 'text/event-stream' if stream else 'application/json'})
    return rpc['id'], build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=timeout)


def result(payload, ident):
    if payload.get('id') != ident or 'error' in payload or not isinstance(payload.get('result'), dict):
        raise ValueError('invalid JSON-RPC response')
    return payload['result']


def candidate_step(url, data):
    ident, response = post(url, {'kind': 'data', 'data': data})
    with response:
        if response.headers.get_content_type() != 'application/json':
            raise ValueError('unexpected candidate content type')
        raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError('candidate response exceeds limit')
    reply = result(strict_json(raw), ident)
    parts = reply.get('parts', []) if reply.get('kind') == 'message' else []
    if len(parts) != 1 or parts[0].get('kind') != 'data':
        raise ValueError('candidate must send one DataPart message')
    return parts[0]['data']


def assess(url, request, stage=lambda _: None):
    ident, response = post(url, {'kind': 'text', 'text': canonical(request).decode()},
                           stream=True, timeout=240)
    artifact = None
    state = None
    with response:
        if response.headers.get_content_type() != 'text/event-stream':
            raise ValueError('assessment must provide A2A streaming')
        for line in iter(lambda: response.readline(16 * 1024 * 1024), b''):
            if not line.startswith(b'data: '):
                continue
            event = result(strict_json(line[6:]), ident)
            if event['kind'] == 'artifact-update':
                artifact = event['artifact']['parts'][0]['data']
            if event['kind'] == 'status-update':
                state = event['status']['state']
                for part in event['status'].get('message', {}).get('parts', []):
                    stage(part['text'])
                if event['final']:
                    break
    if state != 'completed' or artifact is None:
        raise ValueError('assessment returned no complete evidence envelope')
    return artifact


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('url')
    parser.add_argument('--mode', default='reference', choices=sorted(MODES))
    parser.add_argument('--suite', default='community', choices=sorted(SUITES))
    parser.add_argument('--candidate')
    parser.add_argument('--evaluator', default='unspecified')
    parser.add_argument('--relationship', default='unspecified')
    args = parser.parse_args()
    request = dict(participants={'candidate': args.candidate} if args.candidate else {},
                   config=dict(mode=args.mode, suite=args.suite, evaluator=args.evaluator,
                               relationship=args.relationship))
    started = utc()
    last_stage = None

    def record_stage(stage):
        nonlocal last_stage
        if isinstance(stage, str) and len(stage) <= 120 and stage.isprintable():
            last_stage = stage

    try:
        artifact = assess(args.url, request, record_stage)
    except (HTTPError, OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as error:
        # The gateway may have admitted the task. Preserve the failed read and
        # leave the outcome unknown. This receipt is not an evaluator artifact.
        receipt = dict(schema='arquia.agentbeats.transport/1', started_utc=started,
                       finished_utc=utc(), run_state='inconclusive', outcome='evaluator-unconfirmed',
                       reason=type(error).__name__, last_received_stage=last_stage,
                       mode=args.mode, suite=args.suite, adapter_version=LOCK['adapter_version'],
                       expected_kit={name: LOCK[name] for name in ('revision', 'version', 'zip_sha256',
                                                                    'manifest_sha256')},
                       client_environment=dict(os=platform.system(), release=platform.release(),
                                               architecture=platform.machine(),
                                               python=platform.python_version()))
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(artifact, ensure_ascii=False, indent=2))
    return int(artifact['run_state'] == 'failed')


if __name__ == '__main__':
    raise SystemExit(main())
