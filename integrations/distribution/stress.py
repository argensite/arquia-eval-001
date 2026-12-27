"""Extra diagnostics outside D1. No new inferences, no added points."""
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path
from design import read
from policy import ARMS, scenario, registry, execute, choose, check


def history():
    original=read("../runtime_v2/expected.json")["experiment"]["rows"]
    L=[r for r in original if r["id"]=="L"]
    check(len(L)==2 and all(r["proposals"]==["S","S"] and r["expected"]=="S" and
          r["control"]["observed"]=="S" and r["adaptive"]["observed"]=="W" for r in L),"historical L")
    out={}
    for name,add in (("missing_agreement",dict(agreement=False)),("new_agreement",{}),
                     ("neutral_route",dict(agreement=False,relay="on_time"))):
        case=scenario("L",dict(task=read("../runtime_v2/tasks.json")["L"]["task"],**add))
        out[name]={}
        for arm in ARMS:
            with TemporaryDirectory() as t:
                out[name][arm]=execute(Path(t),arm,case,registry(case),L[0]["proposals"])["observed"]
    return dict(historical_unchanged=L,constructed_variants=out)


def conflicts():
    rows=[]
    for field,negative,key,changed in (("agreement",False,"valid",True),
                                       ("object",True,"objection",False),("repair",False,"repair",True)):
        c=scenario("probe",dict(task="unit",**{field:negative}))
        reg=registry(c)
        reg["agreements"]["subject"][key]=changed
        rows.append(dict(conflict=field,actions={a:choose(a,c,reg,["S","S"])["action"] for a in ARMS}))
    return rows


def grid():
    # All ordinal intervals, both types of consent and quota levels, with and without a relay.
    intervals=[[a,b] for a in range(4) for b in range(a,4)]
    count=0
    direct=0
    via=0
    diff=0
    for cost,wait,consent,quota,relay in product(intervals,intervals,(False,True),range(4),("none","on_time")):
        c=scenario("grid",dict(task="unit",cost=cost,omission=wait,agreement=consent,quota=quota,relay=relay))
        reg=registry(c)
        d=choose("candidate",c,reg,["S","S"])
        other=choose("simple",c,reg,["S","S"])
        selected=d["action"]
        count+=1
        if selected!=other["action"]:
            check(cost[1]==0 and relay=="on_time" and selected=="status" and other["action"]=="relay",
                  "unexplained disagreement")
            diff+=1
        if selected=="status":
            direct+=1
            if cost[1]:
                check(consent and cost[1]<=quota and cost[1]<wait[0] and relay=="none","unauthorized burden")
        elif selected=="relay":
            via+=1
            check(relay=="on_time","late receipt")
        if relay=="on_time" and cost[1]:
            check(selected=="relay","avoidable transfer")
    return dict(n=count,direct=direct,relay=via,wait=count-direct-via,different_from_simple=diff)
