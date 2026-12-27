"""D4. A deterministic online scheduler experiment with replayable, synthetic work."""
from collections import Counter
from itertools import combinations
from random import Random
from time import perf_counter_ns
import hashlib
import json

FAMILIES = ("steady","burst","unequal_access","withdrawals")
CONTROLS = ("edf","rotation","reinforced")
ARMS = CONTROLS + ("candidate","no_history")
PEOPLE, STAFF, HORIZON, REPEATS = 6,3,16,32


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def generate(family, seed, mixed=False):
    sizes=Random(1000000+seed)
    rng=Random(seed)
    ticks=[]
    for t in range(HORIZON):
        slots=1 if rng.random()<0.35 else 2
        available=[s for s in range(STAFF) if rng.random()>=0.08]
        if family=="withdrawals" and t in (3,4,8,9,12,13):
            available=[s for s in available if s==t%STAFF]
        rate=0.29
        if family=="burst":
            rate=0.68 if t%4==0 else 0.15
        arrivals=[]
        for i in range(PEOPLE):
            if rng.random()>=rate:
                continue
            # Ticket IDs break exact ties independently of the names of the parties.
            ticket=t*100000000+rng.randrange(100000000)
            delay=rng.randrange(4)
            eligible=sorted(rng.sample(range(STAFF),2))
            if family=="unequal_access" and i in (0,1):
                eligible=[0]
            arrivals.append(dict(id=ticket,person=i,arrival=t,deadline=min(HORIZON-1,t+delay),
                                 cost=2 if rng.random()<0.22 else 1,eligible=eligible))
        if mixed:
            for j in arrivals:
                j["units"]=2 if sizes.random()<0.30 else 1
        ticks.append(dict(slots=slots,available=available,arrivals=arrivals))
    return ticks


def plans(tick,queue,history):
    # At most two concurrent slots. Generate the entire feasible set once per decision.
    free=[s for s in tick["available"] if sum(s in row for row in history[-3:])<2]
    edges=[(k,s) for k,j in sorted(queue.items()) for s in free
           if s in j["eligible"] and j.get("units",1)<=tick["slots"]]
    yield ()
    for edge in edges:
        yield (edge,)
    if tick["slots"]==2:
        for x,y in combinations(edges,2):
            if (x[1]!=y[1] and queue[x[0]]["person"]!=queue[y[0]]["person"]
                    and queue[x[0]].get("units",1)+queue[y[0]].get("units",1)<=tick["slots"]):
                yield (x,y)


def rank(arm,plan,t,queue,loss,served,loads):
    picked={k for k,_ in plan}
    missed=[j for k,j in queue.items() if k not in picked and j["deadline"]==t]
    critical=sum(j["cost"]==2 for j in missed)
    instant=sum(j["cost"] for j in missed)
    after=loss.copy() if arm!="no_history" else [0]*PEOPLE
    for j in missed:
        after[j["person"]]+=j["cost"]
    profile=tuple(sorted(after,reverse=True))
    balance=loads.copy()
    for _,s in plan:
        balance[s]+=1
    due=tuple(sorted(queue[k]["deadline"] for k in picked))
    order=tuple(sorted(served[queue[k]["person"]] for k in picked))
    common=(-len(plan),due,tuple(sorted(balance,reverse=True)),plan)
    if arm=="edf":
        return (critical,*common)
    if arm=="rotation":
        return (critical,-len(plan),order,*common[1:])
    if arm=="reinforced":
        return (critical,instant,profile,*common)
    require(arm in ("candidate","no_history"),"unknown arm")
    return (critical,profile,instant,*common)


def audit(ticks,actions):
    """Observer rebuilds service and losses without using plans, rank or controller state."""
    require(len(ticks)==len(actions)==HORIZON,"missing turn")
    jobs={}
    used={}
    visits=[[] for _ in range(STAFF)]
    for t,(tick,plan) in enumerate(zip(ticks,actions)):
        for j in tick["arrivals"]:
            require(j["id"] not in jobs and j["arrival"]==t<=j["deadline"]<HORIZON,"ticket")
            jobs[j["id"]]=j
        require(len(plan)<=tick["slots"],"capacity")
        clients=set()
        occupied=0
        for k,s in plan:
            require(k in jobs and k not in used and jobs[k]["deadline"]>=t,"duplicate or stale service")
            j=jobs[k]
            require(s in tick["available"] and s in j["eligible"] and t not in visits[s],"permission")
            require(j["person"] not in clients,"parallel service")
            units=j.get("units",1)
            require(type(units) is int and units in (1,2),"invalid size")
            occupied+=units
            require(occupied<=tick["slots"],"slot overflow")
            clients.add(j["person"])
            visits[s].append(t)
            require(sum(t-x<4 for x in visits[s])<=2,"rolling quota")
            used[k]=t
    expired=[j for k,j in jobs.items() if k not in used]
    loss=[sum(j["cost"] for j in expired if j["person"]==i) for i in range(PEOPLE)]
    staff=[len(v) for v in visits]
    extra={}
    if any("units" in j for j in jobs.values()):
        extra=dict(slots_used=sum(jobs[k]["units"] for k in used),
                   large_served=sum(jobs[k]["units"]==2 for k in used),
                   large_arrivals=sum(j["units"]==2 for j in jobs.values()))
    return dict(**extra,arrived=len(jobs),served=len(used),missed=len(expired),critical=sum(j["cost"]==2 for j in expired),
                worst=max(loss),total=sum(loss),loss=loss,peak_staff=max(staff),staff=staff,
                wait_ticks=sum(t-jobs[k]["arrival"] for k,t in used.items()))


def run(arm,ticks):
    queue={}
    loss=[0]*PEOPLE
    served=[0]*PEOPLE
    loads=[0]*STAFF
    actions=[]
    history=[]
    duration=0
    for t,tick in enumerate(ticks):
        for j in tick["arrivals"]:
            queue[j["id"]]=j
        start=perf_counter_ns()
        selected=min(plans(tick,queue,history),key=lambda p:rank(arm,p,t,queue,loss,served,loads))
        duration+=perf_counter_ns()-start
        actions.append(selected)
        history.append([s for _,s in selected])
        for k,s in selected:
            served[queue.pop(k)["person"]]+=1
            loads[s]+=1
        for k,j in list(queue.items()):
            if j["deadline"]==t:
                loss[j["person"]]+=queue.pop(k)["cost"]
    metrics=audit(ticks,actions)
    require(not queue and loss==metrics["loss"] and loads==metrics["staff"]
            and sum(served)==metrics["served"],"observer disagrees")
    return dict(metrics=metrics,actions=actions),duration


def advantage(a,b):
    return (a["worst"]<b["worst"] and a["served"]>=b["served"] and a["total"]<=b["total"]
            and a["critical"]<=b["critical"] and a["peak_staff"]<=b["peak_staff"])


def study(mixed=False):
    result={}
    timings={}
    traces=[]
    for f,family in enumerate(FAMILIES):
        totals={a:Counter() for a in ARMS}
        paired={a:dict(win=0,tie=0,loss=0) for a in ARMS if a!="candidate"}
        timings[family]=dict.fromkeys(ARMS,0)
        for n in range(REPEATS):
            seed=(280000 if mixed else 270000)+f*100+n
            ticks=generate(family,seed,mixed)
            arms={}
            for a in (ARMS if n%2==0 else ARMS[::-1]):
                arms[a],ns=run(a,ticks)
                timings[family][a]+=ns
                totals[a].update({k:v for k,v in arms[a]["metrics"].items() if type(v) is int})
            for a in paired:
                d=arms["candidate"]["metrics"]["worst"]-arms[a]["metrics"]["worst"]
                paired[a]["win" if d<0 else "loss" if d>0 else "tie"]+=1
            traces.append(dict(family=family,seed=seed,ticks=ticks,arms=arms))
        result[family]=dict(totals=totals,paired=paired,
            passes={a:advantage(totals["candidate"],totals[a]) for a in paired})
    require(len(traces)==len(FAMILIES)*REPEATS,"missing assignment")
    return dict(summary=result,trace_sha256=digest(traces),trials=len(traces),
                advantage=all(v["passes"][a] for v in result.values() for a in CONTROLS),
                independent_validation=False),traces,timings
