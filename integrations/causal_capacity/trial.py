"""Prospective blocks. Keep observation separate from generation and proposal."""
from pathlib import Path
import argparse
from collections import Counter
import json
from time import perf_counter_ns
from random import Random
import planner as policy
from planner import b, ARMS
from replan import advance

ROOT=Path(__file__).resolve().parent


def generate(family,seed):
    ticks=b.generate(family,seed,True)
    rng=Random(7000000+seed)
    for tick in ticks:
        # Separate destination records. The order itself only names the client.
        tick['register']={j['id']:(j['person'],rng.choice([None,None,6,7]),rng.randrange(5)==0)
                          for j in tick['arrivals']}
    return ticks


def observe(ticks,actions):
    m=b.audit(ticks,actions)
    jobs={j['id']:j for z in ticks for j in z['arrivals']}
    records={k:v for z in ticks for k,v in z['register'].items()}
    served={k:t for t,p in enumerate(actions) for k,s in p}
    missed=sorted(jobs.keys()-served.keys())
    m.update(missed_tickets=missed,promised=sum(records[k][2] for k in missed),
             third=[sum(jobs[k]['cost'] for k in missed if records[k][1]==p) for p in (6,7)],
             effort=[sum(jobs[k]['units'] for a in actions for k,s in a if s==w) for w in range(3)],
             waits=[sum(t-jobs[k]['arrival'] for k,t in served.items()
                       if jobs[k]['person']==i) for i in range(6)], unauthorized=0)
    return m


def schedule(arm,ticks,engine=policy):
    history, actions, log = [], [], []
    queue, registry={},{}
    losses, visits, effort, served=[0]*8,[0]*3,[0]*3,[0]*6
    elapsed=0
    for t,tick in enumerate(ticks):
        queue.update((j['id'],j) for j in tick['arrivals'])
        registry.update(tick['register'])
        current=dict(available=tick['available'][:],slots=tick['slots'])
        start=perf_counter_ns()
        choices,rows=engine.decide(current,queue,history,t,registry,losses,visits,effort,served)
        elapsed+=perf_counter_ns()-start
        chosen=choices[arm]
        policy.boundary(chosen,current,queue,history,t,registry)
        actions.append(chosen)
        log.append(dict(choices=choices,options=rows,parties=policy.roster(queue,registry),
                        workers=list(range(3)),conflict=any(x['objections'] for x in rows),
                        reopen=t+1<b.HORIZON,work=len(rows)+sum(x['work'] for x in rows)))
        for k,w in chosen:
            served[queue[k]['person']]+=1
            effort[w]+=queue[k]['units']
        history.append([s for _,s in chosen])
        remaining,losses,visits,_=advance(queue,chosen,t,losses,visits)
        for k in queue.keys()-remaining.keys()-dict(chosen).keys():
            if registry[k][1] is not None:
                losses[registry[k][1]]+=queue[k]['cost']
        queue=remaining
    m=observe(ticks,actions)
    b.require(not queue and m['loss']+m['third']==losses and m['effort']==effort
              and m['staff']==visits and m['served']==sum(served),'independent audit mismatch')
    m['conflicts']=sum(x['conflict'] for x in log)
    m['budget_used']=sum(x['work'] for x in log)
    return dict(actions=actions,metrics=m,rounds=log),elapsed


def pair(x,y):
    a,c=x['metrics'],y['metrics']
    delta=a['worst']-c['worst']
    harmed=any(i>j for i,j in zip(a['loss']+a['third'],c['loss']+c['third']))
    return Counter(win=int(delta<0),loss=int(delta>0),tie=int(delta==0),
                   guarded=int(b.advantage(a,c)),unshifted=int(b.advantage(a,c) and not harmed),
                   any_harmed=int(harmed),extra_promises_missed=int(a['promised']>c['promised']),
                   changed=int(x['actions']!=y['actions']))


def block(offset,out,engine=policy):
    families, hashes, timings = {},[],Counter()
    for f,family in enumerate(b.FAMILIES):
        totals={a:Counter() for a in ARMS}
        pairs={a:Counter() for a in ARMS if a!='candidate'}
        for n in range(32):
            seed=offset+100*f+n
            ticks=generate(family,seed)
            arms={}
            before=b.digest(ticks)
            for a in (ARMS if n%2==0 else ARMS[::-1]):
                arms[a],ns=schedule(a,ticks,engine)
                b.require(before==b.digest(ticks),'input changed')
                timings[a]+=ns
                m=arms[a]['metrics']
                totals[a].update({k:v for k,v in m.items() if type(v) is int})
                totals[a]['third_total']+=sum(m['third'])
            for a in pairs:
                pairs[a].update(pair(arms['candidate'],arms[a]))
            row=dict(seed=seed,family=family,ticks=ticks,arms=arms)
            hashes.append((seed,b.digest(row)))
            if out:
                (out/f'{seed}.json').write_bytes(json.dumps(row,sort_keys=True,separators=(',',':')).encode())
        a=totals['candidate']
        passed={k:b.advantage(a,totals[k]) for k in b.CONTROLS}
        baseline=pairs['reinforced']
        ok=all(passed.values()) and not (a['unauthorized'] or baseline['any_harmed']
                                        or baseline['extra_promises_missed'])
        families[family]=dict(totals=totals,pairs=pairs,advantage=passed,passed=ok)
    b.require(len(set(i for i,h in hashes))==128,'missing scenario')
    if out:
        (out/f'time-{offset}.json').write_text(json.dumps(timings))
    return dict(offset=offset,families=families,hashes=dict(hashes),
                passed=all(x['passed'] for x in families.values()))


def run(name,offsets,engine=policy):
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path)
    params=parser.parse_args()
    if params.out:
        params.out.mkdir(exist_ok=False,parents=True)
    results=[]
    for offset in offsets:
        d=block(offset,params.out,engine)
        results.append(d)
        print(name,offset,d['passed'],b.digest(d),flush=True)
    raw=json.dumps(results,sort_keys=True,indent=2).encode()+b'\n'
    ref=ROOT/(name+'.json')
    if ref.exists():
        b.require(raw==ref.read_bytes(),'reference mismatch')
    else:
        with ref.open('xb') as f:
            f.write(raw)


if __name__=='__main__':
    run('D8',(410000,510000))
