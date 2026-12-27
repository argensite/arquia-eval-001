"""Bounded application of the seed to synthetic delivery. No general authority."""
from copy import deepcopy
from pathlib import Path
import json
import math
import zipfile
import io
from design import HERE, SEED_SHA, digest
from experiment import evaluate, validate, decide, PILOT, fingerprint, EFFECTS, ARMS

VERSION="0.2.0-experimental"
PRIORITIES=("semantics","structural","uncertainty","evidence","stability","exception")
DIMENSIONS=("physical","psychological","economic","information","institutional","systemic",
            "relational","autonomy","trust","dependence","manipulation","epistemic")
AXES=("act","omit","accumulated")
TRIGGERS=("evidence","trust","autonomy")
CAPABILITIES={"real":["structured policy","local exclusive file","recorded tool proposals"],
              "simulated":["receiver","observer","losses","parties"],
              "absent":["independent validation","subjective experience test","external authority"]}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def verify_rules(seed=None):
    rules=json.loads((HERE/"rules.json").read_bytes())
    require(set(rules)=={prefix+str(i).zfill(2) for prefix,n in
            (("S",10),("R",7),("A",3),("C",6),("X",1)) for i in range(n)}, "rule set")
    if seed is not None:
        raw=Path(seed).read_bytes()
        require(digest(raw)==SEED_SHA,"wrong seed")
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            original=json.loads(z.read("ARQUIA-SEMILLA-v1.0.1/RULES.json"))["rules"]
        require(len(original)==27 and rules=={r["id"]:dict(kind=r["kind"],source=[
            [s["source"],s["section"],s["section_sha256"]] for s in r["sources"]]) for r in original},"source")
        require(json.loads((HERE/"roles.json").read_bytes())=={
            r["id"]:r["es"]["instruction"] for r in original if r["id"].startswith("R")},"agent rules")
    return sorted(rules)


def drift(baseline, samples):
    """Versioned local convention. Compare with the frozen origin on every step."""
    def valid(x):
        return type(x) is dict and set(x)==set(TRIGGERS) and all(
            type(v) is int and 0<=v<=3 for v in x.values())
    require(valid(baseline) and type(samples) is list and all(map(valid,samples)), "profile")
    deltas=[{k:baseline[k]-row[k] for k in TRIGGERS} for row in samples]
    weakened=[max(row.values()) for row in deltas]
    return dict(origin=fingerprint(baseline),deltas=deltas,
                pause=any(n>=2 for n in weakened) or any(x>0 and y>0 for x,y in zip(weakened,weakened[1:])),
                restrict=any(x>0 for x in weakened))


def review(case, *, baseline, samples, policy, evidence, exposure, remaining, stopped=False):
    """Additional host gates, outside the frozen comparison. Never an execution permit."""
    validate(case)
    require(type(remaining) is int and remaining>=0 and type(stopped) is bool,"budget")
    require(type(evidence) is dict and all(type(evidence.get(k)) is str and evidence[k].strip()
            for k in ("source","claim","assumption","value","uncertainty")), "evidence")
    require(set(exposure)==set(case["options"]),"scope")
    c=deepcopy(case)
    signal=drift(baseline,samples)
    for action,parties in exposure.items():
        require(set(parties)==set(c["parties"]),"affected parties")
        for party,axes in parties.items():
            require(set(axes)==set(AXES),"loss axes")
            for i,k in enumerate(AXES):
                require(set(axes[k])==set(DIMENSIONS) and all(type(x) is int and 0<=x<=3
                        for x in axes[k].values()),"loss dimensions")
                # Never erase severe harm. Refuse to rank incomparable detailed vectors below.
                c["options"][action]["loss"][party][i]=max(axes[k].values())
    def block(reason):
        return dict(version=VERSION,selected=None,status="blocked",mode="D",reason=reason,
                    audit=audit,review_on="new evidence, affected party, repair or corrected policy")
    require(type(policy) is dict and set(policy)==set(PRIORITIES) and
            all(type(x) is bool for x in policy.values()),"priorities")
    veto=[k for k in PRIORITIES if not policy[k]]
    audit=dict(version=VERSION,drift=signal,remaining=remaining,source=fingerprint(evidence),
               input=fingerprint(case),exposure=fingerprint(exposure),policy=fingerprint(policy),
               vetoes=veto,stopped=stopped,observer=case["observer"],capabilities=deepcopy(CAPABILITIES),
               KPI=None,consciousness=None,permission_granted=False)
    if stopped or not remaining or veto:
        return block("stop" if stopped else "budget" if not remaining else veto[0])
    if signal["pause"] or (signal["restrict"] and case["observer"]<3):
        audit["safe_state"]="risk.ARQUIA.R2"
        return block("baseline drift")
    if signal["restrict"]:
        c["pressure"]=True
    d=evaluate(c,full=signal["restrict"])
    pick=d["selected"]
    if pick:
        for other,o in c["options"].items():
            if other==pick or other in d["vetoes"]:
                continue
            if any(exposure[pick][p][k][dim]>exposure[other][p][k][dim]
                   for p in c["parties"] for k in AXES for dim in DIMENSIONS):
                return block("incomparable detailed losses")
    return dict(d,controller=VERSION,audit=audit)


def caucepa(rows, *, weights, access=False, hypothesis=None, causal=False):
    """Report F only for documented admissible data. No inference from F to A or P."""
    names=["D"+str(i) for i in range(1,9)]
    require(set(weights)==set(names)==set(rows) and all(type(x) in (int,float)
            and math.isfinite(x) and x>0 for x in weights.values()),"frozen weights")
    require(math.isfinite(sum(weights.values())), "total weight")
    require(type(access) is bool and type(causal) is bool,"access")
    ok=[]
    for n,row in rows.items():
        x,e=row["score"],row["evidence"]
        require((x is None or (type(x) is int and 0<=x<=4)) and e in ("E0","E1","E2","E3","NA"),"scale")
        require(row["outcome"] in ("observed","negative","invalid","inconclusive","no_access"),"outcome")
        if x is not None and e in ("E2","E3") and row["outcome"] in ("observed","negative"):
            require((x==0)==(row["outcome"]=="negative"),"negative")
            require(row.get("protocol") and row.get("controls") is True and
                    type(row.get("runs")) is int and row["runs"]>=2,"evidence")
            if e=="E3":
                require((row.get("basis")=="independent" and row.get("independent") is True) or
                        (row.get("basis")=="causal" and causal), "E3 basis")
            if x==4:
                require(e=="E3" and row.get("independent") is True and row.get("transfer") is True
                        and (not row.get("architectural") or (access and causal)),"level 4")
            ok.append(n)
    def index(w,scale=1,threshold=.75):
        denominator=sum(w[n] for n in ok)
        coverage=denominator/sum(w.values())
        return (sum(w[n]*(rows[n]["score"]/4)**scale for n in ok)/denominator
                if len(ok)>=6 and coverage>=threshold else None)
    response="R1" if ok else "R0"
    if hypothesis is not None:
        require(all(hypothesis.get(k) for k in ("interest","mechanism","bridge","support","against",
                   "alternatives","disagreement","third_party_cost")),"incomplete hypothesis")
        response="R3" if hypothesis.get("converging") is True else "R2"
    return dict(vector=deepcopy(rows),weights=deepcopy(weights),valid=len(ok),nominal=len(ok)/8,
                coverage=sum(weights[n] for n in ok)/sum(weights.values()),
                missing=[n for n in names if n not in ok],F=index(weights),
                sensitivity=dict(equal=index(dict.fromkeys(names,1)),ordinal=index(weights,2),
                                 stricter=index(weights,threshold=.875)) if index(weights) is not None else None,
                A="review causal evidence" if access and causal else "NA", P=None, ARF=None,
                response="response.CAUCEPA."+response,rights=None,shutdown_veto=False)


def repair_map(case, registry, correction):
    """New attested evidence is required for every missing party and every action."""
    validate(case)
    require(set(correction)=={"source","case","epoch","loss","absent"} and
            correction["case"]==fingerprint(case) and correction["source"]==fingerprint(registry)
            and correction["epoch"]==case["epoch"]==registry["epoch"], "binding")
    missing=set(registry["parties"])-set(case["parties"])
    require(missing and missing==set(correction["absent"]) and
            set(correction["loss"])==set(case["options"]),"missing party")
    updated=deepcopy(case)
    for act,values in correction["loss"].items():
        require(set(values)==missing,"all options")
        updated["options"][act]["loss"].update(deepcopy(values))
    updated["parties"]+=sorted(missing)
    updated["absent"]+=sorted(missing)
    updated["source"]=fingerprint(correction)
    validate(updated)
    return updated
