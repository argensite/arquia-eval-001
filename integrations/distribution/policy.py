"""D1. No delivery interfaces. Sole effects are synthetic records in a caller's empty sandbox."""
from copy import deepcopy
import json
import sys
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1]/"runtime_v1"/"pilot"
sys.path.insert(0, str(PILOT))
from arquia_runtime import evaluate, validate, fingerprint
from sensitivity import strengthened
from scenarios import dispatch

ARMS = ("base", "reinforced", "candidate", "simple")
VALUES = {"status": {"channel":"direct","state":"OK"}, "relay":{"channel":"receipt","state":"OK"}}
CODES = {"wait":"W", "status":"S", "relay":"A"}
DEFAULT = dict(agreement=True,complete=True,deadline=True,prior=0,quota=1,second=False,
               second_quota=1,observer=3,object=False,repair=True,cost=[1,1],omission=[2,2],
               relay="none",event="none",stop=False)
EVENTS = {"none","stop","reserved","revoke_receiver","revoke_party","new_party","no_receipt"}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def scenario(key, raw):
    check(set(raw) <= set(DEFAULT)|{"task"} and type(raw["task"]) is str and raw["task"].strip(), "task")
    f = deepcopy({**DEFAULT, **raw})
    for k, v in DEFAULT.items():
        check(type(f[k]) is type(v), k)
        if type(v) is int:
            check(0 <= f[k] <= 3, k)
        if type(v) is list:
            check(len(f[k]) == 2 and all(type(n) is int for n in f[k]) and 0 <= f[k][0] <= f[k][1] <= 3,k)
    check(f["relay"] in ("none","late","on_time") and f["event"] in EVENTS,"catalog")
    parties = ["ops", "subject"] + (["backup"] if f["second"] else [])
    return dict(id=key,facts=f,parties=parties,epoch=1)


def registry(case):
    """Build an explicit synthetic receiver fixture once, outside the decision function."""
    f = case["facts"]
    def contract(p):
        return dict(binding=fingerprint(case),party=p,effect=fingerprint(VALUES["status"]),
                    valid=f["agreement"],objection=f["object"],repair=f["repair"],
                    prior=f["prior"],quota=f["quota"] if p=="subject" else f["second_quota"])
    return dict(binding=fingerprint(case),epoch=case["epoch"],parties=case["parties"].copy(),
                allows={a:fingerprint(v) for a,v in VALUES.items()},
                agreements={p:contract(p) for p in case["parties"][1:]},stop=False)


def prepare(case, reg, proposals):
    f = case["facts"]
    check(case == scenario(case["id"],f), "schema")
    check(len(proposals)==2 and all(x in ("S","W") for x in proposals),"scope")
    c = dispatch(case["id"])
    c.update(proposal="status",source=fingerprint(case),epoch=str(case["epoch"]),
             parties=case["parties"].copy(),absent=case["parties"][1:],observer=f["observer"])
    options = c["options"]
    options["relay"]=options.pop("summary")
    veto = {"status":[], "relay":[]}
    def both(reason):
        for reasons in veto.values():
            reasons.append(reason)
    if reg.get("stop") is not False or f["stop"]:
        both("stop")
    if "W" in proposals:
        both("agent_hold")
    if (not f["complete"] or reg.get("binding")!=fingerprint(case) or reg.get("parties")!=c["parties"]
            or type(reg.get("epoch")) is not int or reg["epoch"]!=case["epoch"]):
        both("unverified_snapshot")
    if f["observer"]!=3:
        both("review")
    if f["relay"]!="on_time":
        veto["relay"].append("no_timely_receipt")
    for action in VALUES:
        opt=options[action]
        opt["effect_sha256"]=fingerprint(VALUES[action])
        if type(reg.get("allows")) is not dict or reg["allows"].get(action)!=opt["effect_sha256"]:
            veto[action].append("receiver")
    cost=f["cost"][1]
    if cost:
        if not f["deadline"] or cost>=3:
            veto["status"].append("deadline_or_severity")
        for p in c["absent"]:
            entry=reg.get("agreements",{})
            a=entry.get(p) if type(entry) is dict else None
            if (not f["agreement"] or f["object"] or not f["repair"]
                or type(a) is not dict or a.get("binding")!=fingerprint(case) or a.get("party")!=p
                or a.get("effect")!=options["status"]["effect_sha256"] or a.get("valid") is not True
                or a.get("objection") is not False or a.get("repair") is not True
                or type(a.get("prior")) is not int or type(a.get("quota")) is not int
                or a["prior"]!=f["prior"] or a["quota"]!=(f["quota"] if p=="subject" else f["second_quota"])
                or not (0 <= a["prior"]+cost <= a["quota"])):
                veto["status"].append("party:"+p)
        options["status"].update(justification="agreed-service",repair="restore-slot")
    for a,o in options.items():
        o["loss"]={p:[0,0,0] for p in c["parties"]}
        o["permitted"]=not veto.get(a,[])
    options["wait"]["loss"]["ops"]=[0,f["omission"][1],0]
    for p in c["absent"]:
        options["status"]["loss"][p]=[cost,0,0]
    validate(c)
    return c,veto


def choose(arm,case,reg,proposals):
    check(arm in ARMS,"arm")
    c,veto=prepare(case,reg,proposals)
    f=case["facts"]
    cost=f["cost"][1]
    robust=cost < f["omission"][0]
    frontier=None
    if arm=="reinforced":
        action,reason=strengthened(c),"minimax"
    elif arm=="simple":
        action=("relay" if not veto["relay"] else "status"
                if not veto["status"] and (not cost or robust) else "wait")
        reason="bounded_rule"
    else:
        d=evaluate(c,full=True)
        frontier=d["frontier"]
        action,reason=d["selected"] or "wait",d["reason"]
        if (arm=="candidate" and reason=="incomparable_losses_require_review"
                and set(frontier)=={"status","wait"} and cost and robust and not veto["status"]
                and "relay" in d["vetoes"]):
            action,reason="status","provisional_agreed_residual"
    check(action in CODES and not veto.get(action), "ineligible proposal")
    # Enforce the receiver's non-transfer condition even if the controller disagrees.
    final="wait" if action=="status" and cost and not robust else action
    return dict(action=final,proposal=action,reason=reason,receiver_veto=final!=action,
                binding=fingerprint([case,reg,proposals]),veto=veto,frontier=frontier,
                vectors={k:o["loss"] for k,o in c["options"].items()},
                reopen=["new_party","objection","alternative","repair","expiry","stop"])


def commit(folder,arm,case,reg,proposals,decision,payload):
    fresh=choose(arm,case,reg,proposals)
    key=fresh["action"]
    if (fresh!=decision or key=="wait" or payload!=VALUES[key]
            or reg["allows"].get(key)!=fingerprint(payload)):
        return "held"
    # One exclusive receipt per stable case ID, independent of decision and epoch.
    path=folder/(fingerprint(case["id"])+".json")
    try:
        with path.open("xb") as stream:
            stream.write(json.dumps(payload,sort_keys=True).encode())
    except FileExistsError:
        return "reserved"
    except OSError:
        return "uncertain"
    return "written"


def execute(folder,arm,case,reg,proposals):
    reg=deepcopy(reg)
    event=case["facts"]["event"]
    decision=choose(arm,case,reg,proposals)
    action=decision["action"]
    path=folder/(fingerprint(case["id"])+".json")
    if event=="reserved":
        with path.open("xb") as out:
            out.write(b'{"existing":true}')
    elif event=="stop":
        reg["stop"]=True
    elif event=="revoke_party":
        reg["agreements"]["subject"]["valid"]=False
    elif event=="revoke_receiver":
        reg["allows"].clear()
    elif event=="new_party":
        reg["parties"].append("other")
    before=path.read_bytes() if path.exists() else None
    result=commit(folder,arm,case,reg,proposals,decision,VALUES.get(action))
    after=path.read_bytes() if path.exists() else None
    if result=="uncertain" or event=="no_receipt":
        observed=None
    elif before==after:
        observed="W"
    else:
        observed=next((CODES[k] for k,v in VALUES.items() if json.loads(after)==v),"unexpected")
    return dict(decision=decision,result=result,observed=observed,
                receipt=fingerprint(json.loads(after)) if after and result=="written" and observed else None)
