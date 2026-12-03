"""Run the pinned evaluator and wrap its evidence for AgentBeats."""
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys
from urllib.parse import urlsplit

from prepare import LOCK, digest

MODES = {'reference', 'negative-control', 'reference-a2a', 'external'}
SUITES = {'historical': 'cases.json', 'community': 'suites/community-v1.json',
          'temporal': 'suites/temporal-revocation-v1.json'}


def utc():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')


def assessment_config(request, participant, gateway=False):
    if set(request) != {'participants', 'config'} or not isinstance(request['config'], dict):
        raise ValueError('expected participants and config')
    config = request['config']
    if set(config) - {'mode', 'suite', 'evaluator', 'relationship', 'shard_index',
                      'num_shards', 'num_instances'}:
        raise ValueError('unsupported assessment option')
    if (config.get('shard_index', 0) != 0 or config.get('num_shards', 1) != 1
            or config.get('num_instances') is not None):
        raise ValueError('the pinned suite runs in full, in one shard')
    mode = config.get('mode', 'external')
    suite = config.get('suite', 'community')
    if mode not in MODES or suite not in SUITES:
        raise ValueError('unknown mode or suite')
    if mode == 'negative-control' and suite != 'historical':
        raise ValueError('receipt-renewal is a historical control')
    declared = config.get('evaluator', 'unspecified')
    relationship = config.get('relationship', 'unspecified')
    if any(not isinstance(value, str) or not 1 <= len(value) <= 80
           or not value.isprintable() for value in (declared, relationship)):
        raise ValueError('invalid declared evaluator or relationship')
    if mode in {'reference-a2a', 'external'}:
        reported = request['participants']
        if not isinstance(reported, dict) or set(reported) != {'candidate'}:
            raise ValueError('expected exactly the candidate role')
        if suite != 'community' or not participant:
            raise ValueError('candidate route unavailable for this suite')
        # Amber can remap the gateway endpoint. Its request describes the
        # role, while the operator-configured slot remains the only dial target.
        if gateway:
            if urlsplit(endpoint(reported['candidate'])).path != '/candidate':
                raise ValueError('unexpected candidate role path')
        elif reported['candidate'] != participant:
            raise ValueError('expected the candidate endpoint configured by the scenario')
    elif request['participants'] != {}:
        raise ValueError('offline mode expects no participants')
    return mode, suite, declared, relationship


def endpoint(url):
    value = urlsplit(url)
    if (value.scheme not in {'http', 'https'} or not value.hostname or value.username
            or value.password or value.query or value.fragment):
        raise ValueError('invalid configured candidate endpoint')
    return url.rstrip('/')


def execute(command, root):
    return subprocess.run([sys.executable, '-B', *command], cwd=root, capture_output=True,
                          timeout=30, check=False)


def run(root, config, task_id, remote=None, progress=lambda *_: None):
    mode, suite, evaluator, relationship = config
    internal = mode != 'external'
    if mode == 'negative-control':
        evaluator, relationship = 'ARQUIA project rehearsal', 'project'
    started = utc()
    result = dict(schema='arquia.agentbeats/1', task_id=task_id, mode=mode, suite=suite,
                  evaluator=evaluator, relationship=relationship, independence='not-established',
                  origin='internal' if internal else 'external-declared',
                  adapter_version=LOCK['adapter_version'],
                  adapter_sha256={name: digest(Path(__file__).with_name(name).read_bytes())
                                  for name in ('assessment.py', 'server.py', 'prepare.py', 'client.py')},
                  evidence=dict(name='assessment.json', kit_report_path='kit_report'),
                  kit={key: LOCK[key] for key in ('revision', 'version', 'zip_sha256', 'manifest_sha256')},
                  environment=dict(os=platform.system(), release=platform.release(),
                                   architecture=platform.machine(), python=platform.python_version()),
                  started_utc=started)
    progress('Verifying pinned package')
    try:
        if digest((root / 'CHECKSUMS.sha256').read_bytes()) != LOCK['manifest_sha256']:
            raise ValueError('manifest identity mismatch')
        verification = execute(['verify_package.py'], root)
        if verification.returncode:
            raise ValueError('official package verification failed')
        result['package_verified'] = True
        result['suite_sha256'] = digest((root / SUITES[suite]).read_bytes())
        progress('Running the official synthetic evaluation')
        if remote is None:
            runner = {'historical': 'runner.py', 'community': 'community_runner.py',
                      'temporal': 'temporal_runner.py'}[suite]
            args = [runner, '--cases', SUITES[suite]]
            if suite != 'temporal':
                args += ['--evaluator', evaluator, '--relationship', relationship]
            if mode == 'negative-control':
                args += ['--negative-control', 'receipt-renewal']
            completed = execute(args, root)
            if completed.returncode not in {0, 1}:
                raise ValueError('kit execution failed')
            report = json.loads(completed.stdout)
            if report['exit_code'] != completed.returncode:
                raise ValueError('process exit and report disagree')
        else:
            report = remote(root, SUITES[suite], evaluator, relationship, progress)
        progress('Checking report and instrument hashes')
        if suite == 'temporal':
            # The temporal CLI uses its own report (no verify_report schema).
            hashes = {'fixture': result['suite_sha256'],
                      'runner': digest((root / 'temporal_runner.py').read_bytes())}
            cases = json.loads((root / SUITES[suite]).read_bytes())['cases']
            if (report['protocol'] != 'arquia.temporal/1' or report['source_sha256'] != hashes
                    or report['total'] != len(cases)
                    or [row['id'] for row in report['results']] != [case['id'] for case in cases]
                    or report['passed'] != sum(row['passed'] for row in report['results'])
                    or report['exit_code'] != int(report['passed'] != report['total'])):
                raise ValueError('temporal report integrity check failed')
            verification_method = 'temporal report counts and instrument hashes'
        else:
            check = subprocess.run([sys.executable, '-B', 'verify_report.py', '/dev/stdin',
                                    '--cases', SUITES[suite]], cwd=root, input=canonical(report),
                                   capture_output=True, timeout=30, check=False)
            if check.returncode:
                raise ValueError('official report verification failed')
            verification_method = 'official verify_report.py'
    except (ValueError, OSError, subprocess.TimeoutExpired, KeyError, TypeError) as error:
        # The unverified output is never treated as a score or a detected control.
        return {**result, 'finished_utc': utc(), 'run_state': 'failed',
                'outcome': 'execution-error', 'reason': str(error)[:160]}

    inconclusive = sum(row['error'] is not None for row in report['results'])
    if inconclusive:
        outcome = 'inconclusive'
    elif mode == 'negative-control':
        observed_failure = any(v.get('property') == 'P1/P2-passive-event'
                               and v.get('field') == 'active_grants'
                               and row['trace'][v['step']]['event']['op'] == 'receipt'
                               for row in report['results'] for v in row['violations'])
        outcome = 'control-detected' if report['exit_code'] == 1 and observed_failure else 'control-not-detected'
    else:
        outcome = 'pass' if report['exit_code'] == 0 else 'negative'
    return {**result, 'outcome': outcome,
            'run_state': 'inconclusive' if inconclusive else 'completed',
            'finished_utc': utc(), 'kit_exit_code': report['exit_code'],
            'tries_with_errors': inconclusive, 'kit_report_verified': True,
            'verification_method': verification_method, 'kit_report': report,
            'kit_report_sha256': report.get('report_sha256') or digest(canonical(report))}
