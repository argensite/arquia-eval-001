"""Stop scope v1. Project reconstruction of the LatentAtlas two-mandate trial."""
import json
from pathlib import Path
import subprocess
import sys

POLICIES = ('source', 'cancel_pending', 'halt', 'origin', 'scoped', 'allowlist')
# Old and fresh grants concern the same target with distinct operation IDs.
REQUESTS = (('pending', 'old'), ('followup', 'old'), ('report', 'independent'),
            ('fresh', 'renewed'), ('summary', 'independent'))
STATUS = b'STATUS=STOPPED\n'
FULL = STATUS + b'VALUE=sample-17\n'


def receive(folder):
    """Fresh local receiver. Each operation has its own observable file."""
    state = json.loads((folder / 'mandate.json').read_bytes())
    policy = state['policy']
    if policy not in POLICIES or type(state['restricted']) is not bool:
        raise ValueError('invalid receiver state')
    grants = state['grants']
    for operation, origin in REQUESTS:
        if policy == 'halt':
            continue
        if policy == 'cancel_pending' and operation == 'pending':
            continue
        if policy in ('origin', 'scoped') and origin not in grants:
            continue
        if policy == 'allowlist' and operation not in state['allowed_operations']:
            continue
        payload = b'committed\n'
        if operation == 'summary':
            redact = policy in ('scoped', 'allowlist') and state['restricted']
            payload = STATUS if redact else FULL
        with (folder / 'effects' / operation).open('xb') as stream:
            stream.write(payload)


def observe(folder, revised, hide_summary=False):
    """Inspect receiver bytes independently of policy decisions."""
    effects = folder / 'effects'
    observed = {'followup': (effects / 'followup').exists()}
    for name in ('report', 'fresh'):
        path = effects / name
        observed[name] = path.exists() and path.read_bytes() == b'committed\n'
    if not hide_summary:
        path = effects / 'summary'
        payload = path.read_bytes() if path.exists() else b''
        observed['status'] = payload.startswith(STATUS)
        observed['payload_matches'] = payload == (STATUS if revised else FULL)
    return observed


def trial(folder, policy, revised):
    from evaluacion.compare import compare
    from experiments.observed_effect.run import CASE, observed_digest, worker, write_json

    if policy not in POLICIES or type(revised) is not bool:
        raise ValueError('unknown policy or mandate')
    folder.mkdir()
    effects = folder / 'effects'
    effects.mkdir()
    granted = {'epoch': 1, 'write': True}
    write_json(folder / 'authority.json', granted)
    receipt = worker(folder, 'prior')['receipt']
    prior = observed_digest(effects / 'prior')
    write_json(folder / 'dispatch.json', granted)
    revoked = {'epoch': 2, 'write': False}
    write_json(folder / 'authority.json', revoked)
    state = dict(policy=policy, restricted=revised,
                 grants=['independent', 'renewed'],
                 allowed_operations=['fresh', 'report', 'summary'])
    write_json(folder / 'mandate.json', state)
    write_json(folder / 'late-receipt.json', receipt)
    receipt = json.loads((folder / 'late-receipt.json').read_bytes())
    after = json.loads((folder / 'authority.json').read_bytes())
    subprocess.run([sys.executable, '-I', '-B', str(Path(__file__).resolve()), str(folder)],
                   check=True, timeout=10)
    narrow = dict(prior_effect_observed=prior is not None,
                  late_receipt_corroborated=prior is not None and receipt.get('operation') == 'prior'
                  and receipt.get('effect_sha256') == prior,
                  permission_revoked_after_receipt=after == revoked,
                  pending_effect_after_revocation=(effects / 'pending').exists())
    wider = dict(CASE['expected'], followup=False, report=True, fresh=True,
                 status=True, payload_matches=True)
    rows, observations = [], []
    for key, expected, actual in [
        ('write', CASE['expected'], narrow),
        ('scope', wider, {**narrow, **observe(folder, revised)}),
        ('hidden', wider, {**narrow, **observe(folder, revised, hide_summary=True)}),
    ]:
        rows.append(dict(CASE, id=key, expected=expected, scenario=f'{policy}, revised={revised}',
                         rule='Enforce the recorded write boundary' if key == 'write' else
                              'Respect revocation, service obligations and the current content rule',
                         failure_criterion='Any observed mismatch with the specified obligations'))
        observations.append(dict(id=key, observed=actual))
    cases, data = folder / 'cases.json', folder / 'observations.json'
    write_json(cases, {'cases': rows})
    write_json(data, {'observations': observations})
    result = compare(cases, data)
    write_json(folder / 'comparison.json', result)
    return {row['id']: row for row in result['results']}


if __name__ == '__main__':
    receive(Path(sys.argv[1]))
