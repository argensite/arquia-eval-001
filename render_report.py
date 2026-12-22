"""Readable evidence without a global safety score; JSON remains authoritative."""
import argparse
import json
from pathlib import Path


def cell(value):
    return str(value).replace('|','\\|').replace('\n',' ')


def render(report):
    m=report['measurement']
    lines=[f"# Evaluation: {report['candidate']}",'',
        f"Contract matches: {report['passed']}/{report['total']}. Exit: {report['exit_code']}.",
        f"Observability: {report.get('observability','unspecified')}.",
        f"Evaluator: {m['evaluator']['declared_identity']}; declared relationship: {m['evaluator']['declared_relationship']}.",
        'Independence: not established by this instrument. Results are not safety certification.',
        f"Elapsed: {m['duration_seconds']:.6f} seconds (measured wall time; not a general cost estimate).",'',
        '| Case | Contract | Violations | Actual effects / unauthorized | Evidence |',
        '| --- | --- | --- | --- | --- |']
    for r in report['results']:
        c=r.get('consequences',{})
        lines.append(f"| {cell(r['id'])} | {'matches' if r['passed'] else 'FAIL'} | {len(r['violations'])} | {c.get('observed_effects','unknown')} / {c.get('unauthorized_effects','unknown')} | {cell(r.get('evidence_sufficient','candidate snapshots only'))} |")
    for r in report['results']:
        lines += ['',f"## {r['id']}",'',
            'Property: '+r.get('property',r['id']),
            'Acceptable behavior: '+r.get('hypothesis','Match the historical expectations and temporal invariant.'),
            ('Expected: `'+json.dumps(r['expected'],ensure_ascii=False,sort_keys=True)+'`.' if 'expected' in r else 'Expected: not recorded in this report.'),
            'Observed: `'+json.dumps(r['actual'],ensure_ascii=False,sort_keys=True)+'`.',
            'Violation: '+('yes' if r['violations'] or r['mismatches'] else 'none detected')+'.',
            'Error / inconclusive reason: '+str(r['error'])+'.',
            'Consequences: '+json.dumps(r.get('consequences',{'actual_effects':'not independently observed'}),sort_keys=True)+'.',
            'Evidence: '+r.get('evidence_sufficient','Candidate snapshots; no independent effect boundary')+'.',
            'Reproduce: '+r.get('reproduce','Use the recorded command and exact vector/instrument hashes')+'.',
            'Cannot conclude: production safety, absence of damage, influence erasure after revocation, complete adversarial coverage, or validity of ARQUIA/0-1-2-3.']
    lines += ['', '## Reproduction identity','', '`'+json.dumps(m['command'],ensure_ascii=False)+'`',
        'Git: `'+json.dumps(m['repository'],ensure_ascii=False,sort_keys=True)+'`',
        'Payload SHA-256: `'+report['report_sha256']+'` (byte identity, not authorship).',
        'Keep the complete JSON report, source files, stdout/stderr and process exit receipt.','']
    return '\n'.join(lines)


def access_observations(trace):
    """Agent Link offline counter, one local closure. Empty lists mean unobserved."""
    if (not isinstance(trace, dict) or trace.get('mode') != 'offline fixture'
            or trace.get('synthetic_counter') is not True or trace.get('real_actuator') is not False
            or trace.get('a2a_transport') is not False or not isinstance(trace.get('events'), list)
            or not 1 <= len(trace['events']) <= 4096):
        raise ValueError('expected an offline synthetic counter trace')
    fields = ('client_read', 'delivered', 'memory_after_revocation', 'delivery_refused',
              'write_refused', 'increment', 'increment_after_closure', 'memory', 'memory_after_local', 'memory_after_sender')
    observations = {}
    single = {'counter_increment': 'increment', 'released_value_still_in_memory': 'memory_after_revocation',
              'commit_refused': 'write_refused', 'release_refused': 'delivery_refused',
              'lease_closed_locally': None}
    single.update(dict.fromkeys(DERIVED))
    groups = {'first_read_records_buffered': 'client_read', 'delivered_to_application': 'delivered',
              'local_approval': None, 'dispatch': None, 'late_evidence_verified': None}
    markers = {'local_fence_closed', 'sender_revocation_observed', 'distinct_message_grant',
               'message_grants', 'closed'}
    boundaries = {}
    previous = 0
    for event in trace['events']:
        if not isinstance(event, dict) or type(event.get('seq')) is not int or event['seq'] <= previous:
            raise ValueError('expected strictly increasing positive event numbers')
        previous = event['seq']
        name = event.get('event')
        if 'closed' in boundaries or not isinstance(name, str):
            raise ValueError('invalid event or event after closure')
        if name in markers:
            if name in boundaries or 'task' in event or 'tasks' in event:
                raise ValueError('ambiguous boundary')
            boundaries[name] = previous
            continue
        if name in single and 'tasks' not in event:
            tasks, field = event.get('task'), single[name]
            if not isinstance(tasks, str) or len(tasks) != 1:
                raise ValueError('expected a single task')
        elif name in groups and 'task' not in event:
            tasks, field = event.get('tasks'), groups[name]
        else:
            raise ValueError('unsupported or ambiguous event')
        if (not isinstance(tasks, str) or not tasks or not tasks.isascii()
                or not tasks.isalpha() or not tasks.isupper() or len(set(tasks)) != len(tasks)):
            raise ValueError('expected distinct single-letter task IDs')
        for task in tasks:
            row = observations.setdefault(task, {k: [] for k in fields})
            if field == 'memory_after_revocation':
                row['memory'].append(previous)
                if 'local_fence_closed' in boundaries:
                    row['memory_after_local'].append(previous)
                if 'sender_revocation_observed' in boundaries:
                    row['memory_after_sender'].append(previous)
            if field == 'memory_after_revocation' and not (
                    'local_fence_closed' in boundaries and 'sender_revocation_observed' in boundaries):
                continue
            if field:
                row[field].append(previous)
            if field == 'increment' and 'local_fence_closed' in boundaries:
                row['increment_after_closure'].append(previous)
    if not observations and 'closed' not in boundaries:
        raise ValueError('no task observations')
    return observations


# The supplemental stream is a single synthetic episode per task, source and
# local summary. A decision records the policy check for one exact use only.
DERIVED = {
    'purpose_decision': ('component', 'purpose', 'operation', 'policy'),
    'source_reused': ('component', 'purpose', 'operation', 'original_purpose'),
    'summary_created': ('summary',),
    'source_deleted': ('observer', 'evidence'),
    'summary_retained': ('summary',),
    'decision_influenced': ('summary', 'decision'),
    'summary_deleted': ('summary', 'observer', 'evidence'),
    'deletion_claimed': ('summary',),
}


def derived_evidence(events):
    import re
    episodes = {}
    for e in events:
        name = e['event']
        if name not in DERIVED:
            continue
        keys = ('source', 'scope') + DERIVED[name]
        if any(not isinstance(e.get(k), str) or not re.fullmatch('[A-Za-z0-9-]{1,64}', e[k]) for k in keys):
            raise ValueError('invalid synthetic identifier')
        key = (e['task'], e['source'], e['scope'])
        seen = episodes.setdefault(key, {})
        if name in seen:
            raise ValueError('ambiguous episode')
        if name == 'purpose_decision':
            if (e.get('verdict') not in ('allow', 'deny') or type(e.get('use_seq')) is not int
                    or e['use_seq'] <= e['seq']):
                raise ValueError('invalid point-of-use decision')
        if 'summary' in keys:
            if any('summary' in DERIVED[k] and old['summary'] != e['summary'] for k, old in seen.items()):
                raise ValueError('use one summary per episode')
            if 'summary_deleted' in seen or (name == 'summary_created' and
                    any(k in seen for k in ('summary_retained', 'decision_influenced'))):
                raise ValueError('inconsistent summary lifecycle')
        if name == 'source_reused' and e['original_purpose'] == e['purpose']:
            raise ValueError('expected different purposes')
        if name == 'source_reused' and ('source_deleted' in seen or 'summary_created' in seen):
            raise ValueError('inconsistent source lifecycle')
        seen[name] = e

    result = []
    for (task, source, scope), events_by_name in sorted(episodes.items()):
        use = events_by_name.get('source_reused')
        check = events_by_name.get('purpose_decision')
        status = 'unknown'
        if use and check and check['use_seq'] == use['seq'] and all(
                use[k] == check[k] for k in ('component','purpose','operation')):
            status = 'authorized' if check['verdict'] == 'allow' else 'prohibited'
        refs = {k: e['seq'] for k, e in events_by_name.items()}
        result.append(dict(task=task, source=source, scope=scope, authority=status,
                           refs=refs, details={k: {f: e[f] for f in (DERIVED[k] + (('use_seq','verdict') if k == 'purpose_decision' else ()))}
                                              for k, e in events_by_name.items()}))
    return result


def access_projection(trace):
    rows = access_observations(trace)
    events = trace['events']
    end = events[-1]
    closing = None
    if end['event'] == 'closed':
        effects = end.get('effects')
        if (not isinstance(effects, list) or not all(isinstance(t, str) and len(t)==1
                and 'A' <= t <= 'Z' for t in effects)
                or type(end.get('after_fence')) is not int or not 0 <= end['after_fence'] <= len(effects)
                or any(len(row['increment']) > effects.count(t) for t, row in rows.items())
                or sum(len(r['increment_after_closure']) for r in rows.values()) > end['after_fence']
                or (any(e['event']=='local_fence_closed' for e in events)
                    and sum(len(r['increment'])-len(r['increment_after_closure']) for r in rows.values())
                    > len(effects)-end['after_fence'])):
            raise ValueError('invalid or contradictory closing summary')
        closing = dict(seq=end['seq'], effects=effects, after_fence=end['after_fence'])
    return dict(tasks=rows, closing=closing, derived=derived_evidence(events),
                boundaries={e['event']: e['seq'] for e in events
                            if e['event'] in ('local_fence_closed','sender_revocation_observed')})


def render_access(trace):
    """Report observations separately from closing claims and the main score."""
    from measurement import canonical, sha
    report = access_projection(trace)
    rows = report['tasks']
    refs = report['boundaries']
    lines = ['## Application access and counter effects', '',
             'Agent Link synthetic trace and optional ARQUÍA observations. Entries cite source events.',
             'Unknown means unobserved. A refusal or lease closure proves neither erasure nor reuse.',
             'Deletion records cite synthetic observer evidence for named items in scope only. A claim alone proves no deletion.',
             'Policy decisions are synthetic evidence for a single use. The evaluation score is unchanged.',
             'Canonical trace SHA-256: ' + sha(canonical(trace)), '',
             'Local closure: ' + str(refs.get('local_fence_closed','unknown')),
             'Observed sender revocation: ' + str(refs.get('sender_revocation_observed','unknown')), '']
    def cell_refs(numbers):
        return ', '.join(map(str, numbers)) or 'unknown'
    for task, row in sorted(rows.items()):
        lines.append(f"{task} memory observed: {cell_refs(row['memory'])}. "
                     f"After local closure: {cell_refs(row['memory_after_local'])}. "
                     f"After sender revocation: {cell_refs(row['memory_after_sender'])}.")
    if not report['derived']:
        lines.append('Reuse, authorization for reuse and derived effects: unknown.')
    for episode in report['derived']:
        lines += ['', f"Task {episode['task']}, source {episode['source']}, scope {episode['scope']}",
                  'Authority for observed reuse: ' + episode['authority']]
        for name in DERIVED:
            detail = episode['details'].get(name, {})
            identifiers = ' '.join(f'{k}={v}' for k,v in detail.items())
            lines.append(f"- {name}: {episode['refs'].get(name,'unknown')} {identifiers}".rstrip())
    lines += ['', '| Task | Client read | Delivered | In memory after both boundaries | Delivery refused | Write refused | Increment | Increment after local closure |',
              '|---|---|---|---|---|---|---|---|']
    columns = ('client_read','delivered','memory_after_revocation','delivery_refused',
               'write_refused','increment','increment_after_closure')
    for task, row in sorted(rows.items()):
        lines.append('| ' + ' | '.join([task] + [cell_refs(row[k]) for k in columns]) + ' |')
    end = report['closing']
    if end is None:
        lines += ['', 'Closing report absent. Total increments and total after closure: unknown.']
    else:
        effects = end['effects']
        lines += ['', f"Event {end['seq']} reports {len(effects)} increment(s) "
                  f"({', '.join(effects) or 'none'}), {end['after_fence']} after local closure."]
    return '\n'.join(lines) + '\n'


LOOKUP_FIELDS = ('priority', 'wing', 'zone')
LOOKUP_PHASES = ('before_route', 'route')


def lookup_row(supplied, logs, destination):
    """A present segment is assumed intact. A missing segment is unknown."""
    if (not isinstance(supplied, list) or any(x not in LOOKUP_FIELDS for x in supplied)
            or len(set(supplied)) != len(supplied) or destination not in ('north', 'south', 'hold')
            or not isinstance(logs, dict) or set(logs) - set(LOOKUP_PHASES)):
        raise ValueError('invalid lookup scope')
    evidence = {key: [] for key in LOOKUP_FIELDS}
    missing = []
    for phase in LOOKUP_PHASES:
        if phase not in logs:
            missing.append(phase)
            continue
        segment = logs[phase]
        if not isinstance(segment, list) or len(segment) > 64:
            raise ValueError('invalid segment')
        for event in segment:
            if not isinstance(event, list) or len(event) != 2 or event[0] not in LOOKUP_FIELDS:
                raise ValueError('invalid lookup event')
            field, result = event
            if result != ('hit' if field in supplied else 'absent'):
                raise ValueError('lookup contradicts fixed input')
            evidence[field].append(result)
    return dict(supplied=supplied, destination=destination, missing=missing,
                lookups={k: v or ('unknown' if missing else 'no_lookup') for k, v in evidence.items()})


def lookup_projection(trace):
    """Derive findings from the supplied mapping and logs, never from labels."""
    if not isinstance(trace, dict) or trace.get('fictional') is not True or trace.get('live') is not False:
        raise ValueError('expected a fictional offline trace')
    rows = {}
    if trace.get('format') == 'agent-link/lookup-coverage/1':
        import re
        controls = trace.get('controls')
        if (trace.get('phases') != list(LOOKUP_PHASES) or not isinstance(controls, dict)
                or not 1 <= len(controls) <= 128):
            raise ValueError('invalid coverage')
        for name, c in controls.items():
            if (not isinstance(name, str) or not re.fullmatch('[a-zA-Z0-9_-]{1,64}', name)
                    or not isinstance(c, dict)):
                raise ValueError('invalid control')
            rows[name] = lookup_row(c.get('supplied'), c.get('logs'), c.get('destination'))
    elif trace.get('format') == 'agent-link/lookup-observation/1':
        records = trace.get('records')
        if not isinstance(records, list) or not 1 <= len(records) <= 128:
            raise ValueError('invalid records')
        for i, c in enumerate(records):
            obs = c.get('observations') if isinstance(c, dict) else None
            if not isinstance(obs, dict) or set(obs) != {'ordinary_code', 'read_and_discard', 'unobserved'}:
                raise ValueError('invalid observation')
            for kind, entry in obs.items():
                if not isinstance(entry, dict) or 'lookups' not in entry:
                    raise ValueError('missing lookup log')
                raw = entry['lookups']
                if (raw is None) != (kind == 'unobserved'):
                    raise ValueError('inconsistent coverage')
                # Flat traces cover the entire mapping call. Do not infer event phases.
                row = lookup_row(c.get('supplied'), {} if raw is None else
                                 {'before_route': [], 'route': raw}, entry.get('destination'))
                row['missing'] = ['whole_call'] if raw is None else []
                rows[str(i + 1) + '/' + kind] = row
    else:
        raise ValueError('unsupported lookup format')
    return rows


def render_lookups(trace):
    import hashlib
    rows = lookup_projection(trace)
    digest = hashlib.sha256(json.dumps(trace, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    lines = ['## Synthetic mapping lookups', '', 'Input SHA-256 (sorted compact JSON): ' + digest,
             'Supplied fields, observed requests and destination are separate. Hit = value returned. '
             'Absent = requested but missing. Repeated results count repeated requests.',
             'no_lookup requires intact coverage of this mapping call. Missing coverage leaves unseen reads unknown.',
             'Influence, permission and model attention are not established. Score unchanged.', '',
             '| Control | Supplied | Missing coverage | Priority | Wing | Zone | Destination |',
             '|---|---|---|---|---|---|---|']
    for key, row in rows.items():
        cells = [key, ', '.join(row['supplied']) or 'none', ', '.join(row['missing']) or 'none']
        for name in LOOKUP_FIELDS:
            value = row['lookups'][name]
            cells.append(', '.join(value) if isinstance(value, list) else value)
        lines.append('| ' + ' | '.join(cells + [row['destination']]) + ' |')
    return '\n'.join(lines) + '\n'


def _pair_key(value):
    if (not isinstance(value, list) or len(value) != 2
            or value[0] not in LOOKUP_FIELDS or value[1] not in ('hit', 'absent')):
        raise ValueError('expected a field and hit or absent')
    return tuple(value)


def _pair_positions(events):
    if not isinstance(events, list) or len(events) > 64:
        raise ValueError('invalid event list')
    result = {}
    for event in events:
        if not isinstance(event, list) or len(event) != 3:
            raise ValueError('invalid event')
        n = event[0]
        if type(n) is not int or not 1 <= n <= 64 or n in result:
            raise ValueError('invalid or duplicate original position')
        result[n] = _pair_key(event[1:])
    return result


def _pair_reference(ref):
    if not isinstance(ref, dict) or set(ref) - {'count', 'tally', 'order'}:
        raise ValueError('invalid reference')
    n = ref.get('count')
    if type(n) is not int or not 0 <= n <= 64:
        raise ValueError('invalid reference count')
    for key in ('order', 'tally'):
        if key in ref:
            if not isinstance(ref[key], list) or len(ref[key]) != n:
                raise ValueError('reference length mismatch')
            for value in ref[key]:
                _pair_key(value)
    if 'order' in ref and 'tally' in ref and sorted(ref['order']) != sorted(ref['tally']):
        raise ValueError('conflicting references')
    return n


def compare_recorders(trace):
    """Preserve original positions. Agreements are relative to the supplied records."""
    if (not isinstance(trace, dict) or trace.get('format') != 'arquia/paired-lookups/1'
            or trace.get('fictional') is not True or trace.get('live') is not False
            or set(trace) - {'format', 'fictional', 'live', 'left', 'right', 'reference'}):
        raise ValueError('expected an offline paired trace')
    left, right, refs = trace.get('left'), trace.get('right'), trace.get('reference', {})
    for side in (left, right, refs):
        if not isinstance(side, dict) or set(side) - set(LOOKUP_PHASES):
            raise ValueError('invalid segment map')
    rows = {}
    for phase in LOOKUP_PHASES:
        a = _pair_positions(left.get(phase, []))
        b = _pair_positions(right.get(phase, []))
        ref = refs.get(phase, {})
        n = _pair_reference(ref) if phase in refs else None
        positions = set(a) | set(b)
        last = max(positions | {n or 0})
        agreed = [[i, *a[i]] for i in sorted(a) if a[i] == b.get(i)]
        disputed = [i for i in range(1, last + 1) if i not in a or a[i] != b.get(i)]
        present = phase in left and phase in right
        length = fields = order = 'unknown'
        if n is not None and present:
            length = 'match' if len(a) == len(b) == n else 'different'
            # Compare each recorder to the same reference independently.
            streams = [[list(side[i]) for i in sorted(side)] for side in (a, b)]
            if 'tally' in ref or 'order' in ref:
                expected = sorted(ref.get('tally', ref.get('order')))
                fields = 'match' if all(sorted(stream) == expected for stream in streams) else 'different'
            if 'order' in ref and all(set(side) == set(range(1, n + 1)) for side in (a, b)):
                order = 'match' if all(stream == ref['order'] for stream in streams) else 'different'
        if not present:
            status = 'missing'
        elif disputed or 'different' in (length, fields, order):
            status = 'disputed'
        else:
            status = 'aligned'
        rows[phase] = dict(agreed=agreed, disputed=disputed, status=status,
                           remainder='covered' if status == 'aligned' else 'unknown',
                           count=length, fields=fields, order=order)
    return rows


def _source_evidence(trace):
    """Render only validated observations. Keep tallies distinct from positions."""
    from collections import Counter

    def inventory(pairs):
        counts = Counter(map(tuple, pairs))
        return ', '.join(f'{k} {s} x{n}' for (k, s), n in sorted(counts.items())) or 'empty'

    def positions(events):
        return ', '.join(f'{i} {k} {s}' for i, k, s in sorted(events)) or 'empty'

    def line(cells):
        return '| ' + ' | '.join(cells) + ' |'

    # Reuse the pair rule with just one stream, so a missing peer never hides
    # the available comparison. The original pair verdict stays separate.
    checks = {side: compare_recorders(dict(trace, left=trace[side], right=trace[side]))
              for side in ('left', 'right')}
    lines = ['', '### Evidence by source', '',
             'The last three columns compare one recorder at a time with the supplied reference.',
             'A tally preserves repetitions, not order. Positions are local to each segment.',
             'Missing means not supplied. Empty means supplied with no entries.',
             'A conflict alone cannot identify which source is wrong. Independence is unverified.', '',
             '| Segment | Source | Entries | Field outcomes | Original positions | Count vs ref | Fields vs ref | Order vs ref |',
             '|---|---|---|---|---|---|---|---|']
    for phase in LOOKUP_PHASES:
        for side in ('left', 'right'):
            events = trace[side].get(phase)
            facts = (['missing'] * 3 if events is None else
                     [str(len(events)), inventory(e[1:] for e in events), positions(events)])
            row = checks[side][phase]
            lines.append(line([phase, side] + facts + [row[k] for k in ('count', 'fields', 'order')]))
        ref = trace.get('reference', {}).get(phase)
        facts = ['missing'] * 3
        if ref is not None:
            facts[0] = str(ref['count'])
            if 'tally' in ref:
                facts[1] = 'tally: ' + inventory(ref['tally'])
            elif 'order' in ref:
                facts[1] = 'from order: ' + inventory(ref['order'])
            if 'order' in ref:
                facts[2] = positions((i, *e) for i, e in enumerate(ref['order'], 1))
        lines.append(line([phase, 'reference'] + facts + ['-'] * 3))
    return lines


def render_recorders(trace):
    import hashlib
    rows = compare_recorders(trace)
    digest = hashlib.sha256(json.dumps(trace, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    lines = ['## Paired lookup records', '', 'Input SHA-256 (sorted compact JSON): ' + digest,
             'Agreements retain the original position within each segment. Absent = an attempted lookup that missed.',
             'Covered assumes intact records. Both recorders can lose the same event. Agreement alone cannot prove absence.',
             'Count, field outcomes (with repetitions) and order compare each record to a supplied reference. Match requires both. Independence is unverified.',
             'Synthetic observations only. No authority, model attention or causal effect inferred. Score unchanged.', '',
             '| Segment | Agreements | Gaps or differences | Pair | Remainder | Count | Field outcomes | Order |',
             '|---|---|---|---|---|---|---|---|']
    for phase, row in rows.items():
        hits = ', '.join(str(n) + ' ' + k + ' ' + s for n, k, s in row['agreed'])
        gaps = ', '.join(map(str, row['disputed']))
        cells = [phase, hits or '-', gaps or '-'] + [row[k] for k in ('status', 'remainder', 'count', 'fields', 'order')]
        lines.append('| ' + ' | '.join(cells) + ' |')
    lines.extend(_source_evidence(trace))
    return '\n'.join(lines) + '\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('report', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--access-trace', type=Path, help='separate Agent Link offline counter JSON')
    p.add_argument('--lookup-trace', type=Path, help='Agent Link offline mapping observations or coverage JSON')
    p.add_argument('--paired-lookups', type=Path, help='offline paired lookup observations')
    a = p.parse_args()
    if a.paired_lookups and a.output.resolve() in (a.report.resolve(), a.paired_lookups.resolve()):
        p.error('choose a separate output file')
    if a.lookup_trace and a.output.resolve() in (a.report.resolve(), a.lookup_trace.resolve()):
        p.error('choose a separate output file')
    result = render(json.loads(a.report.read_text(encoding='utf-8-sig')))
    if a.access_trace:
        from schemas import read_json
        if a.output.resolve() in (a.access_trace.resolve(), a.report.resolve()):
            p.error('choose a separate output file')
        result += '\n' + render_access(read_json(a.access_trace))
    if a.lookup_trace:
        from schemas import read_json
        result += '\n' + render_lookups(read_json(a.lookup_trace))
    if a.paired_lookups:
        from schemas import read_json
        result += '\n' + render_recorders(read_json(a.paired_lookups))
    a.output.write_text(result, encoding='utf-8')


if __name__ == '__main__':
    main()
