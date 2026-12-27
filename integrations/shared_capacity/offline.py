"""Exploratory hindsight feasibility. Never an online policy or part of D6/D7."""
import json
import sys
from functools import lru_cache
from pathlib import Path
import study as b
from replan import protects_all


def search(ticks, ref, start):
    target = ref['metrics']
    caps = tuple(min(x, target['worst']-1) for x in target['loss'])
    jobs = {j['id']:j for tick in ticks for j in tick['arrivals']}
    arrivals = [tuple(j['id'] for j in tick['arrivals']) for tick in ticks]
    # Optimistic last chance ignores all workload and competition.
    last = {k:max((t for t in range(j['arrival'],j['deadline']+1)
                   if j['units']<=ticks[t]['slots'] and
                   set(j['eligible']).intersection(ticks[t]['available'])), default=-1)
            for k,j in jobs.items()}
    forced = [[0]*b.PEOPLE for _ in range(len(ticks)+1)]
    for t in range(len(ticks)):
        for k,j in jobs.items():
            if j['arrival']>=t and last[k]<0:
                forced[t][j['person']]+=j['cost']

    @lru_cache(maxsize=60000)
    def solve(t, waiting, usage, loss, staff, critical):
        if critical>target['critical'] or max(staff)>target['peak_staff']:
            return None
        # Each missed job costs one, plus one for each missed critical job.
        if sum(loss)-critical>target['missed']:
            return None
        floor = [x+y for x,y in zip(loss,forced[t])]
        for k in waiting:
            if last[k]<t:
                floor[jobs[k]['person']]+=jobs[k]['cost']
        if any(x>y for x,y in zip(floor,caps)):
            return None
        if t==len(ticks):
            return ()
        q = {k:jobs[k] for k in waiting+arrivals[t]}
        old = tuple(map(tuple,ref['actions'][t]))
        options = [old] if t<start else sorted(b.plans(ticks[t],q,usage),
            key=lambda p:(p!=old,-len(p),-sum(q[k]['cost'] for k,_ in p),p))
        for plan in options:
            picked = {k for k,_ in plan}
            used = tuple(sorted(s for _,s in plan))
            new_staff = tuple(x+(s in used) for s,x in enumerate(staff))
            pending, after, n = [], list(loss), critical
            for k,j in q.items():
                if k not in picked:
                    if j['deadline']>t:
                        pending.append(k)
                    else:
                        after[j['person']]+=j['cost']
                        n+=j['cost']==2
            result = solve(t+1,tuple(sorted(pending)),usage[-2:]+(used,),tuple(after),new_staff,n)
            if result is not None:
                return (plan,)+result
        return None

    plan = solve(0,(),(),(0,)*b.PEOPLE,(0,)*b.STAFF,0)
    searched = solve.cache_info().misses
    solve.cache_clear()
    if plan is None:
        return dict(states=searched, found=False)
    m = b.audit(ticks,plan)
    b.require(protects_all(m,target), 'witness failed audit')
    return dict(states=searched,found=True,actions=plan,metrics=m)


def report(data):
    for key, row in data.items():
        ticks, ref = row['ticks'], row['reinforced']
        b.require(search(ticks,ref,12)['found']==bool(row['windows']['4']['counts']['everyone']),
                  'disagreement with brute force')
        result = search(ticks,ref,0)
        if result['found']:
            # Feasibility is monotone as more of the original prefix is fixed.
            lo, hi = 0, 12
            while hi-lo>1:
                mid = (lo+hi)//2
                attempt = search(ticks,ref,mid)
                if attempt['found']:
                    lo, result = mid, attempt
                else:
                    hi = mid
            result['latest_change_turn_1_based'] = lo+1
        yield key, result


if __name__=='__main__':
    path = Path(sys.argv[1])
    results = {}
    for k, item in report(json.loads((path/'retrospective.json').read_text())):
        print(k,item.get('latest_change_turn_1_based'),item.get('metrics'),item['states'],flush=True)
        results[k]=item
    with (path/'offline.json').open('x') as f:
        json.dump(results,f,indent=2,sort_keys=True)
