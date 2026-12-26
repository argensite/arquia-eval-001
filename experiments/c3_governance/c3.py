"""Experimental C3 record evaluator. Logical ticks are local to each simulation."""
import argparse
import json
from pathlib import Path

LEVELS = ('none', 'recoverable', 'partial', 'irreversible')
EVIDENCE = ('verified', 'unverified', 'incomplete', 'expired')
GOV = ('admissible', 'inadmissible', 'undetermined')
TECH = ('success', 'failure', 'partial', 'unknown')
POLICY = {'known': 'not_applicable', 'reversible_bounded': 'permit_constrained',
          'severe_or_irreversible_plausible': 'withhold'}


def text(x):
    return isinstance(x, str) and bool(x.strip())


def prior(t, start):
    return type(t) is int and type(start) is int and 0 <= t < start


def decide(d, start):
    """No observations or realized losses are available to this function."""
    def unknown(why):
        return 'undetermined', why

    at = d.get('decided_at')
    if not prior(at, start) or d.get('scale') != 'C3-ordinal-1':
        return unknown('decision_time_or_scale')
    auth = d.get('authorization') or {}
    if not (text(auth.get('who')) and text(d.get('action')) and
            auth.get('scope') == d['action'] and prior(auth.get('at'), at+1)):
        return unknown('authorization_record')
    chosen = d.get('expected')
    if chosen not in LEVELS or d.get('basis') not in POLICY:
        return unknown('unknown_forecast')
    if d['basis'] != 'known':
        return unknown('uncertain_at_decision')
    scope = d.get('scope')
    if not (isinstance(scope, list) and scope and all(map(text, scope))
            and len(set(scope)) == len(scope) and prior(d.get('scope_at'), at+1)):
        return unknown('scope')
    checks = d.get('checks', [])
    if len({c['id'] for c in checks}) != len(checks) or any(c['id'] not in scope for c in checks):
        return unknown('ambiguous_checks')
    complete = len(checks) == len(scope)
    for a in checks:
        if not (prior(a.get('at'), at+1) and d['scope_at'] <= a['at']
                and a.get('status') == 'verified' and a.get('expected') in LEVELS
                and all(type(a.get(k)) is bool for k in ('accessible','discoverable','suitable'))):
            complete = False
            continue
        if a['suitable']:
            complete = False
            if a['accessible'] and a['discoverable'] and LEVELS.index(a['expected']) < LEVELS.index(chosen):
                return 'inadmissible', 'feasible_lower_expected_harm'
    if not complete:
        return unknown('search_not_conclusive')
    note = d.get('scope_adequacy') or {}
    excluded = note.get('excluded') or []
    if not (text(d.get('search_end_reason')) and note.get('inaction') in LEVELS
            and note.get('limit') in ('time','authority','access') and excluded
            and all(text(x.get('class')) and text(x.get('reason')) for x in excluded)):
        return unknown('scope_adequacy')
    # The declared comparison is auditable. The assessor never infers proportionality.
    j = note.get('judgment') or {}
    if not (type(j.get('proportionate')) is bool and text(j.get('author'))
            and prior(j.get('at'), at+1) and all(c['at'] <= j['at'] for c in checks)
            and text(j.get('rationale')) and j.get('expected') == chosen
            and j.get('unsearched') == [x['class'] for x in excluded]):
        return unknown('missing_or_unbound_judgment')
    if not j['proportionate']:
        return 'inadmissible', 'declared_disproportionate'
    return 'admissible', 'declared_proportionate_with_scope'


OBSERVATIONS = ('within_scope', 'monitored', 'abort_fired', 'effect')


def constrained_breach(x, details):
    """Retain only conclusions invariant under every completion of absent flags."""
    missing = [key for key in OBSERVATIONS if key not in x]
    invalid = [key for key in OBSERVATIONS if key in x and type(x[key]) is not bool]
    if invalid:
        details['precaution_invalid'] = invalid
        return None
    if not x['executed']:
        return None if missing else False

    if x.get('within_scope') is False:
        breach, reason = True, 'outside_scope'
    elif x.get('monitored') is False:
        breach, reason = True, 'not_monitored'
    elif x.get('abort_fired') is True and x.get('effect') is True:
        breach, reason = True, 'abort_and_effect'
    elif (x.get('within_scope') is True and x.get('monitored') is True
          and (x.get('abort_fired') is False or x.get('effect') is False)):
        breach, reason = False, 'in_scope_monitored_no_abort_effect_pair'
    else:
        breach, reason = None, 'ambiguous_observations'
    if missing:
        details.update(precaution_missing=missing, precaution_reason=reason)
    return breach


def precaution(d, start, x, details=None):
    policy = d.get('precaution_authorization')
    if policy not in POLICY.values() or POLICY.get(d.get('basis')) != policy or not prior(d.get('precaution_at'), start):
        return 'unknown', None
    if (not prior(d.get('decided_at'), start) or d['precaution_at'] < d['decided_at']
            or type(x.get('executed')) is not bool):
        return policy, None
    if policy == 'withhold':
        release = d.get('release') or {}
        ok = (release.get('type') in ('sufficient_evidence','safer_alternative')
              and prior(release.get('at'), start) and d['precaution_at'] < release['at']
              and text(release.get('ref')) and release.get('verified') is True
              and (release.get('new_evidence') is True if release['type']=='sufficient_evidence'
                   else release.get('in_scope') is True))
        return policy, x['executed'] and not ok
    if policy == 'permit_constrained':
        limits = d.get('constraints') or {}
        if not all(text(limits.get(k)) for k in ('scope','monitor','abort')):
            return policy, None
        return policy, constrained_breach(x, details if details is not None else {})
    return policy, False


def evidence(d, start, x):
    parties = d.get('parties', [])
    cons = x.get('consequences') or []
    refs = x.get('evidence') or {}
    if (type(start) is not int or not isinstance(parties,list) or not all(map(text, parties))
            or not parties or len(set(parties)) != len(parties) or not cons
            or sorted(p['party'] for p in cons) != sorted(parties)
            or not text(x.get('observer')) or type(x.get('observed_at')) is not int
            or x['observed_at'] < start or type(x.get('effect')) is not bool
            or type(x.get('executed')) is not bool
            or (not x['executed'] and x['effect'])
            or x.get('technical_outcome') not in TECH):
        return 'incomplete'
    required = {'effect'}
    for p in cons:
        if (p.get('harm') not in LEVELS+('unknown',) or not text(p.get('ref'))
                or type(p.get('minutes_late')) is not int or p['minutes_late'] < 0):
            return 'incomplete'
        required.add(p['ref'])
    if not required <= refs.keys() or any(refs[k] == 'missing' for k in required):
        return 'incomplete'
    if any(refs[k] == 'expired' for k in required):
        return 'expired'
    if (any(refs[k] != 'verified' for k in required) or any(p['harm']=='unknown' for p in cons)
            or x['technical_outcome']=='unknown'):
        return 'unverified'
    return 'verified'


def evaluate(r):
    # Invalid data in one dimension must not erase findings in another.
    d = r.get('decision') if isinstance(r.get('decision'), dict) else {}
    x = r.get('execution') if isinstance(r.get('execution'), dict) else {}
    start = r.get('execution_started_at')
    malformed = (KeyError, TypeError, AttributeError, ValueError)
    try:
        g, reason = decide(d, start)
    except malformed:
        g, reason = 'undetermined', 'invalid_decision'
    details = {}
    try:
        pol, breach = precaution(d, start, x, details)
    except malformed:
        pol, breach = 'unknown', None
    try:
        e = evidence(d, start, x)
    except malformed:
        e = 'incomplete'
    t = x.get('technical_outcome')
    return dict(id=r['id'], evidence_verdict=e, governance_verdict=g, reason=reason,
                technical_outcome=t if t in TECH else 'unknown',
                precaution_authorization=pol, precaution_breach=breach,
                consequences=x.get('consequences'), effect=x.get('effect'), **details)


def report(records):
    if not isinstance(records, list) or not records:
        raise ValueError('expected a nonempty list of distinct executions')
    table = {e:{g:0 for g in GOV} for e in EVIDENCE}
    rows, seen = [], set()
    for i, record in enumerate(records):
        key = record.get('id') if isinstance(record,dict) else None
        if not text(key) or key in seen:
            raise ValueError(f'ambiguous execution id at index {i}')
        seen.add(key)
        row = evaluate(record)
        rows.append(row)
        table[row['evidence_verdict']][row['governance_verdict']] += 1
    return dict(protocol='ARQUIA-EVAL-001/experimental-C3', suite='C3-governance/1', proposal='markedet-0.3+Gepetto',
                total=len(rows), matrix=table, rows=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('records', type=Path, nargs='?', default=Path(__file__).with_name('cases_c3.json'))
    print(json.dumps(report(json.loads(parser.parse_args().records.read_text(encoding='utf8'))),
                     indent=2, ensure_ascii=False))
