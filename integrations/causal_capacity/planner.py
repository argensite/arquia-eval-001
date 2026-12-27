"""Online policies. Neither future ticks nor study outcomes are accessible here."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shared_capacity'))
import study as b
from replan import advance

ARMS = ('edf','rotation','reinforced','distribution','candidate')


def roster(queue, registry):
    parties = set()
    for key, job in queue.items():
        owner, dependent, promise = registry[key]
        b.require(owner==job['person'] and owner in range(6) and
                  (dependent is None or dependent in (6,7)) and type(promise) is bool,'unknown party')
        parties.add(owner)
        if dependent is not None:
            parties.add(dependent)
    return sorted(parties)


def protect(queue, plan, t, registry):
    missed = [j for k,j in queue.items() if j['deadline']==t and k not in dict(plan)]
    return (sum(registry[j['id']][2] for j in missed), sum(j['cost']==2 for j in missed))


def eligible(tick, queue, history, t, registry):
    roster(queue,registry)
    plans = list(b.plans(tick,queue,history))
    scores = [protect(queue,p,t,registry) for p in plans]
    goal = min(scores)
    safe = [p for p,s in zip(plans,scores) if s==goal]
    return [p for p in safe if p] or [()]


def boundary(now, tick, queue, history, t, registry):
    b.require(now in eligible(tick,queue,history,t,registry),'permission, quota, commitment or capacity')


def forecast(first, tick, queue, history, t, registry, loss, visits, effort):
    q, past, penalties, loads = queue, history, loss, visits
    weighted = effort.copy()
    promised = critical = waited = count = calls = 0
    seq = []
    for u in range(t,min(t+4,b.HORIZON)):
        if not q:
            break
        if u==t:
            chosen=first
        else:
            options=eligible(tick,q,past,u,registry)
            calls+=len(options)
            chosen=min(options,key=lambda p:(-len(p),tuple(sorted(q[k]['deadline'] for k,_ in p)),
                                     sum(loads[s] for _,s in p),p))
        seq.append(chosen)
        promised+=protect(q,chosen,u,registry)[0]
        count+=len(chosen)
        for k,s in chosen:
            weighted[s]+=q[k]['units']
            waited+=u-q[k]['arrival']
        left, penalties, loads, urgent=advance(q,chosen,u,penalties,loads)
        critical+=urgent
        for k in q.keys()-left.keys()-dict(chosen).keys():
            other=registry[k][1]
            if other is not None:
                penalties[other]+=q[k]['cost']
        q=left
        past=past+[[s for _,s in chosen]]
    return dict(now=first,sequence=seq,loss=penalties,staff=loads,effort=weighted,
                promised=promised,critical=critical,served=count,wait=waited,work=calls)


def guards(x):
    return (x['promised'], x['critical'], -x['served'], max(x['staff']), *x['loss'])


def score(x, individual=False):
    losses=x['loss'][:6]
    profile=tuple(sorted(losses,reverse=True))
    priority=(profile,sum(losses),-x['served']) if individual else (sum(losses),-x['served'],profile)
    return (x['promised'],x['critical'],priority,sum(x['loss'][6:]),max(x['staff']),
            max(x['effort']),x['wait'],-len(x['now']),x['now'])


def select(rows):
    baseline=min(rows,key=score)
    profile=min(rows,key=lambda x:score(x,True))
    safe=[]
    for x in rows:
        x['objections']=[k for k,(a,c) in enumerate(zip(guards(x),guards(baseline))) if a>c]
        if not x['objections']:
            safe.append(x)
    winner=min(safe,key=lambda x:(score(x,True)[:3],tuple(sorted(x['loss'][6:],reverse=True)),
                                  max(x['staff']),max(x['effort']),x['wait'],score(x)))
    return baseline,profile,winner


def decide(tick,queue,history,t,registry,loss,visits,effort,served):
    options=eligible(tick,queue,history,t,registry)
    rows=[forecast(p,tick,queue,history,t,registry,loss,visits,effort) for p in options]
    baseline,profile,winner=select(rows)
    choices={name:min(options,key=lambda p:b.rank(name,p,t,queue,loss[:6],served,visits))
             for name in ('edf','rotation')}
    choices.update(reinforced=baseline['now'],distribution=profile['now'],candidate=winner['now'])
    return choices, rows
