"""D6/D7 only. Replay and one-action intervention, never imported by the trial."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'shared_capacity'))
import replan as r
import study as b


def timeline(ticks, arm, override=None):
    queue, usage, actions, log = {}, [], [], []
    loss, staff = [0]*6, [0]*3
    for t, tick in enumerate(ticks):
        queue.update((j['id'], j) for j in tick['arrivals'])
        plan = r.choose(arm, t, tick, queue, usage, loss, staff)
        if override and override[0] == t:
            plan = override[1]
        b.require(plan in b.plans(tick, queue, usage), 'infeasible intervention')
        actions.append(plan)
        after, losses, loads, urgent = r.advance(queue, plan, t, loss, staff)
        missed = [k for k in queue if k not in after and k not in dict(plan)]
        log.append(dict(queue=list(queue), loss_before=loss, staff_before=staff,
                        quota_left=[2-sum(s in u for u in usage[-3:]) for s in range(3)],
                        action=plan, missed=missed, critical=urgent))
        usage.append([s for _,s in plan])
        queue, loss, staff = after, losses, loads
    return log, b.audit(ticks, actions)


def diagnostic(row):
    ticks, arms = row['ticks'], row['arms']
    a, c = arms[r.CANDIDATE], arms[r.CONTROL]
    if a['actions'] == c['actions']:
        return None
    t = next(i for i,(x,y) in enumerate(zip(a['actions'],c['actions'])) if x!=y)
    paths = {}
    for arm in (r.CANDIDATE, r.CONTROL):
        log, m = timeline(ticks, arm)
        b.require(m == arms[arm]['metrics'], 'reconstruction mismatch')
        paths[arm] = dict(log=log, metrics=m)
    prefix = paths[r.CANDIDATE]['log'][t]
    jobs = {j['id']:j for z in ticks for j in z['arrivals']}
    q = {k:jobs[k] for k in prefix['queue']}
    history = [[s for _,s in p] for p in a['actions'][:t]]
    forecasts = list(r.forecasts(t,ticks[t],q,history,prefix['loss_before'],prefix['staff_before']))
    def best(arm):
        def key(x):
            critical, profile, expired, tail = x
            return critical, ((profile,expired) if arm==r.CANDIDATE else (expired,profile)), tail
        critical, profile, expired, tail = min(forecasts,key=key)
        b.require(tail[-2]==arms[arm]['actions'][t], 'wrong action')
        return dict(critical=critical, worst_first=profile, expired=expired,
                    now=tail[-2], projected=tail[-1])
    predicted = {arm:best(arm) for arm in paths}
    alt_log, alt = timeline(ticks,r.CANDIDATE,(t,c['actions'][t]))
    lost = lambda arm: {k for step in paths[arm]['log'] for k in step['missed']}
    return dict(seed=row['seed'],family=row['family'],turn=t+1,ticks=ticks,
                paths=paths, forecasts=predicted, alternatives=len(forecasts),
                first_override=dict(actions=[x['action'] for x in alt_log],metrics=alt),
                foregone=sorted(lost(r.CANDIDATE)-lost(r.CONTROL)),
                rescued=sorted(lost(r.CONTROL)-lost(r.CANDIDATE)),
                delta=[x-y for x,y in zip(a['metrics']['loss'],c['metrics']['loss'])],
                guarded=b.advantage(a['metrics'],c['metrics']))


def run():
    rows = []
    for series in ('D6','D7'):
        summary, traces, _ = r.experiment(series)
        b.require(json.loads((ROOT.parent/'shared_capacity'/(series+'.json')).read_bytes())==summary,series)
        for trial in traces:
            d = diagnostic(trial)
            if d:
                rows.append(dict(series=series, **d))
    b.require(len(rows)==22 and sum(x['guarded'] for x in rows)==3,'unexpected history')
    return rows


if __name__=='__main__':
    rows=run()
    p = ROOT/'history.json'
    raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()+b'\n'
    if p.exists():
        b.require(p.read_bytes()==raw,'history mismatch')
    else:
        p.write_bytes(raw)
    for x in rows:
        f=x['forecasts']
        a,c=[x['paths'][k]['metrics'] for k in (r.CANDIDATE,r.CONTROL)]
        print(x['seed'],x['turn'],x['delta'],[a[k]-c[k] for k in ['served','total','critical','peak_staff']],
              x['guarded'],x['first_override']['metrics']==c,
              f[r.CANDIDATE]['expired']-f[r.CONTROL]['expired'])
