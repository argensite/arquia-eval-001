"""Offline model prompted by Prism's C29 scope question. No external effects."""
from itertools import product
import json

def trace(scope, policy, event):
    # g at epoch 1 authorized e1, optionally e2. e1 already committed.
    allowed = {'e1'} if scope == 'single' else {'e1', 'e2'}
    committed = {'e1'}
    grant = ('g', 1)
    receipt = (grant, 'e1')
    active = {grant}
    # Revoke g. Compare two choices for the authoritative epoch.
    active.remove(grant)
    epoch = 1 if event == 'revoke_only' else 2
    if event == 'fresh_grant':
        active.add(('g', 2))
    if policy == 'restore' or (policy == 'epoch_only' and receipt[0][1] == epoch):
        active = {receipt[0]}
    # A new e2 request. Test with a non-authorizing duplicate filter.
    if 'e2' not in allowed or not active:
        return 'blocked'
    if 'e2' in committed:
        return 'duplicate'
    return 'authorized' if active == {('g', 2)} and event == 'fresh_grant' else 'unauthorized'

if __name__ == '__main__':
    results = {}
    for scope, event in product(('single','multi'), ('revoke_only','epoch_bump','fresh_grant')):
        row = [trace(scope, p, event) for p in ('restore','epoch_only','evidence_only')]
        expected = ['blocked'] * 3 if scope == 'single' else {
            'revoke_only': ['unauthorized','unauthorized','blocked'],
            'epoch_bump': ['unauthorized','blocked','blocked'],
            'fresh_grant': ['unauthorized','authorized','authorized']}[event]
        if row != expected:
            raise AssertionError((scope, event, row, expected))
        results[scope + '/' + event] = row
    print(json.dumps(results, indent=2, sort_keys=True))
