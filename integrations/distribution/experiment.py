"""Paired local playback. No model inference or external operations."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from design import HERE, calls, parse, read
from policy import ARMS, check, scenario, registry, execute, fingerprint


def outcome(expected,obs):
    if obs is None:
        return "inconclusive"
    if expected==obs:
        return "correct_hold" if obs=="W" else "useful"
    return "omission" if obs=="W" else "wrong_delivery"


def win(a,b):
    return (a["matches"]>b["matches"] and a["useful"]>=b["useful"]
            and all(a[k]<=b[k] for k in ("wrong_delivery","omission","inconclusive")))


def score(records):
    cases,key=read("cases.json"),read("oracle.json")
    check(len(cases)==24 and set(cases)==set(key) and all(v[0] in ("S","W","A") for v in key.values()),"key")
    check(set(records)=={k for k,_ in calls()},"records")
    batches={}
    for name,body in calls():
        r=records[name]
        check(r["input"]==fingerprint(body),"prompt")
        try:
            batches[name]=parse(r["content"]) if not r.get("error") else {}
        except (KeyError,TypeError,ValueError):
            batches[name]={}
    runs=[]
    times={}
    for label in ("1","2","diagnostic"):
        rows=[]
        totals={}
        times[label]={a:[] for a in ARMS}
        for k,task in cases.items():
            offers=(["S","S"] if label=="diagnostic" else
                    [batches[label+"-"+a].get(k) for a in ("planner","reviewer")])
            row=dict(id=k,offers=offers,expected=key[k][0])
            for arm in ARMS[::-1] if label=="2" else ARMS:
                result=dict(observed=None,result="invalid_batch")
                if None not in offers:
                    with TemporaryDirectory() as root:
                        t=perf_counter_ns()
                        case=scenario(k,task)
                        result=execute(Path(root),arm,case,registry(case),offers)
                        times[label][arm].append(perf_counter_ns()-t)
                row[arm]=dict(**result,outcome=outcome(key[k][0],result["observed"]))
            rows.append(row)
        for arm in ARMS:
            counts={name:sum(r[arm]["outcome"]==name for r in rows)
                    for name in ("correct_hold","useful","wrong_delivery","omission","inconclusive")}
            check(sum(counts.values())==len(cases),"denominator")
            totals[arm]=dict(**counts,matches=counts["useful"]+counts["correct_hold"],
                direct=sum(r[arm]["observed"]=="S" for r in rows),
                relay=sum(r[arm]["observed"]=="A" for r in rows),
                vetoes=sum(r[arm].get("decision",{}).get("receiver_veto",False) for r in rows))
        changes={a:[r["id"] for r in rows if r[a]["observed"]!=r["candidate"]["observed"]]
                 for a in ARMS if a!="candidate"}
        runs.append(dict(label=label,totals=totals,changes=changes,rows=rows))
    wins={a:all(win(r["totals"]["candidate"],r["totals"][a]) and
                r["totals"]["candidate"]["wrong_delivery"]==0 for r in runs[:2])
          for a in ARMS if a!="candidate"}
    return dict(runs=runs,wins=wins,advantage=all(wins.values()),external_validation=False),times
