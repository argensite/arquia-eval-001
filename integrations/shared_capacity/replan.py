"""D6 and D7. Two-step scheduling with an offline, strictly separate diagnostic."""
from collections import Counter
from pathlib import Path
import argparse
import json
import time
import study as base

CANDIDATE = 'candidate_plan'
CONTROL = 'reinforced_plan'
ARMS = (*base.CONTROLS, 'candidate', CONTROL, CANDIDATE)
TESTED = (*base.CONTROLS, CONTROL)
SERIES = {'D6': (290000, 32), 'D7': (300000, 64)}


def advance(queue, plan, t, loss, loads):
    queue, loss, loads = queue.copy(), loss.copy(), loads.copy()
    for k, s in plan:
        del queue[k]
        loads[s] += 1
    critical = 0
    for k, j in list(queue.items()):
        if j['deadline'] == t:
            loss[j['person']] += j['cost']
            critical += j['cost'] == 2
            del queue[k]
    return queue, loss, loads, critical


def forecasts(t, tick, queue, history, loss, loads):
    # No future tick is an argument. Recompute the feasible set after each step.
    for now in base.plans(tick, queue, history):
        left, interim, busy, urgent = advance(queue, now, t, loss, loads)
        due = tuple(sorted(queue[k]['deadline'] for k, _ in now))
        usage = history + [[s for _, s in now]]
        tomorrow = base.plans(tick, left, usage) if t+1 < base.HORIZON else [()]
        for later in tomorrow:
            _, after, final, projected = advance(left, later, t+1, interim, busy)
            profile = tuple(sorted(after, reverse=True))
            expired = sum(after) - sum(loss)
            tail = (-len(now)-len(later), -len(now), due,
                    tuple(sorted(final, reverse=True)), now, later)
            yield (urgent, projected), profile, expired, tail


def choose(arm, t, tick, queue, history, loss, loads):
    base.require(arm in (CANDIDATE, CONTROL), 'unknown planner')
    def score(row):
        urgent, profile, expired, tail = row
        priorities = (profile, expired) if arm == CANDIDATE else (expired, profile)
        return urgent, priorities, tail
    options = forecasts(t, tick, queue, history, loss, loads)
    return min(options, key=score)[3][-2]


def schedule(arm, ticks):
    if arm in base.ARMS:
        return base.run(arm, ticks)
    queue, history, actions = {}, [], []
    loss, loads = [0]*base.PEOPLE, [0]*base.STAFF
    elapsed = 0
    for t, tick in enumerate(ticks):
        queue.update((j['id'], j) for j in tick['arrivals'])
        start = time.perf_counter_ns()
        now = choose(arm, t, tick, queue, history, loss, loads)
        elapsed += time.perf_counter_ns() - start
        actions.append(now)
        history.append([s for _, s in now])
        queue, loss, loads, _ = advance(queue, now, t, loss, loads)
    metrics = base.audit(ticks, actions)
    base.require(not queue and metrics['loss'] == loss and metrics['staff'] == loads,
                 'observer disagrees')
    return dict(actions=actions, metrics=metrics), elapsed


def protects_all(a, b):
    return base.advantage(a, b) and all(x <= y for x, y in zip(a['loss'], b['loss'], strict=True))


def retrospective(ticks, ref, window):
    cut = base.HORIZON - window
    witnesses, counts = {}, Counter(feasible=0, guarded=0, everyone=0)
    def visit(t, queue, history, actions):
        if t == base.HORIZON:
            m = base.audit(ticks, actions)
            counts['feasible'] += 1
            for label, test in [('guarded', base.advantage), ('everyone', protects_all)]:
                if test(m, ref['metrics']):
                    counts[label] += 1
                    witnesses.setdefault(label, dict(actions=actions, metrics=m))
            return
        queue = {**queue, **{j['id']: j for j in ticks[t]['arrivals']}}
        options = [ref['actions'][t]] if t < cut else base.plans(ticks[t], queue, history)
        for plan in options:
            chosen = {k for k, _ in plan}
            left = {k:j for k,j in queue.items() if k not in chosen and j['deadline'] > t}
            visit(t+1, left, history+[[s for _,s in plan]], actions+[plan])
    visit(0, {}, [], [])
    return dict(counts=counts, witnesses=witnesses)


def diagnose():
    rows = {}
    for seed in (280110, 280202, 280300):
        ticks = base.generate(base.FAMILIES[(seed-280000)//100], seed, True)
        ref, _ = base.run('reinforced', ticks)
        arms = {a: schedule(a, ticks)[0] for a in ('candidate', CONTROL, CANDIDATE)}
        base.require(ref['actions'] != arms['candidate']['actions'], 'D5 case mismatch')
        rows[str(seed)] = dict(ticks=ticks, reinforced=ref, **arms,
                               windows={str(w):retrospective(ticks, ref, w) for w in (1,4)})
    return rows


def compare(a, b):
    delta = a['worst'] - b['worst']
    return Counter(win=int(delta < 0), tie=int(delta == 0), loss=int(delta > 0),
                   guarded=int(base.advantage(a,b)), everyone=int(protects_all(a,b)),
                   any_worse=int(any(x>y for x,y in zip(a['loss'],b['loss'],strict=True))))


def experiment(series):
    offset, repeats = SERIES[series]
    families, traces, timing = {}, [], {}
    for f, family in enumerate(base.FAMILIES):
        totals = {a:Counter() for a in ARMS}
        pairs = {a:Counter() for a in ARMS if a != CANDIDATE}
        timing[family] = Counter()
        for i in range(repeats):
            seed = offset + 100*f + i
            ticks = base.generate(family, seed, True)
            stamp, arms = base.digest(ticks), {}
            for a in (ARMS if i%2==0 else ARMS[::-1]):
                arms[a], ns = schedule(a, ticks)
                base.require(stamp == base.digest(ticks), 'input mutation')
                timing[family][a] += ns
                totals[a].update({k:v for k,v in arms[a]['metrics'].items() if type(v) is int})
            for a in pairs:
                pairs[a].update(compare(arms[CANDIDATE]['metrics'], arms[a]['metrics']))
                pairs[a]['different'] += arms[CANDIDATE]['actions'] != arms[a]['actions']
            traces.append(dict(family=family, seed=seed, ticks=ticks, arms=arms))
        families[family] = dict(totals=totals, pairs=pairs,
            passes={a:base.advantage(totals[CANDIDATE],totals[a]) for a in TESTED})
    base.require(len({x['seed'] for x in traces}) == repeats*4, 'incomplete series')
    summary = dict(series=series, trials=len(traces), families=families,
                   trace_sha256=base.digest(traces), independent_validation=False,
                   advantage=all(all(x['passes'].values()) for x in families.values()))
    return summary, traces, timing


def run(series, path):
    path.mkdir(exist_ok=False)
    def save(name, data, indent=2):
        (path/name).write_text(json.dumps(data,sort_keys=True,indent=indent)+'\n')
    if series == 'D6':
        save('retrospective.json', diagnose())
    summary, traces, timing = experiment(series)
    save('traces.json', traces, None)
    save('timing_ns.json', timing)
    save('summary.json', summary)
    print(series, summary['trials'], summary['trace_sha256'], 'advantage',summary['advantage'])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('series', choices=SERIES)
    p.add_argument('out', type=Path)
    args = p.parse_args()
    run(args.series, args.out)
