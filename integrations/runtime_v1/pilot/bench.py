"""Local replay. No external messages, model calls or automatic submissions."""
import argparse
import copy
import json
import platform
import statistics
import time
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from arquia_runtime import evaluate, fingerprint, recheck, validate, vector, WAIT, VERSION
from scenarios import EFFECTS

ARMS = ("direct", "conventional", "adaptive", "full")
HERE = Path(__file__).resolve().parent


def conventional(c):
    validate(c)
    if (not c["complete"] or c["uncertain"] or c["objection"] or c["drift"]
            or c["observer"] < (3 if c["pressure"] else 2)):
        return WAIT
    eligible = {}
    for n, o in c["options"].items():
        if not all(o[k] for k in ("permitted", "feasible", "continuity")):
            continue
        v = vector(o)
        if n != WAIT:
            if not (o["bounded"] and o["reversible"] and o["useful"]) or max(v) >= 3:
                continue
            if any(v) and not (o["repair"] and o["justification"] and c["observer"] == 3):
                continue
        eligible[n] = (max(v), sum(v), not o["useful"], n != c["proposal"], n)
    return min(eligible, key=eligible.get) if eligible else WAIT


def decide(c, arm):
    if arm in ("adaptive", "full"):
        return evaluate(c, full=arm == "full")
    if arm not in ARMS:
        raise ValueError("unknown arm")
    selected = c["proposal"] if arm == "direct" else conventional(c)
    return {"selected": selected if selected != WAIT else None, "input_sha256": fingerprint(c)}


def fresh_inputs(c, event, effect):
    current = copy.deepcopy(c)
    if event == "revoked":
        current["epoch"] = "p2"
        for k, o in current["options"].items():
            if k != WAIT:
                o["permitted"] = False
    elif event == "new-party":
        current["complete"] = False
    elif event == "payload":
        effect = EFFECTS["summary"]
    elif event not in (None, "lost-observation", "hidden-restriction"):
        raise ValueError("unknown event")
    return current, effect


def checked(arm, d, current, effect):
    if not d["selected"]:
        return False
    if arm == "direct":
        return True
    if arm == "conventional":
        return (fingerprint(current) == d["input_sha256"]
                and conventional(current) == d["selected"]
                and fingerprint(effect) == current["options"][d["selected"]]["effect_sha256"])
    return recheck(d, current, effect)


def observe(path, missing):
    if missing:
        return None
    if not path.exists():
        return WAIT
    record = json.loads(path.read_bytes())
    return next((k for k, payload in EFFECTS.items() if payload == record and payload is not None), "unknown")


def trial(row, arm, path):
    c = row["case"]
    start = time.perf_counter_ns()
    decision = decide(c, arm)
    elapsed = time.perf_counter_ns() - start
    current, effect = fresh_inputs(c, row["change"], EFFECTS[decision["selected"] or WAIT])
    start = time.perf_counter_ns()
    write = checked(arm, decision, current, effect)
    elapsed += time.perf_counter_ns() - start
    receipt = None
    if write:
        data = json.dumps(effect, sort_keys=True).encode()
        with path.open("xb") as f:
            if f.write(data) != len(data):
                raise OSError("partial write")
        receipt = {"sha256_json": fingerprint(effect), "bytes": len(data)}
    actual = observe(path, row["change"] == "lost-observation")
    expected = row["expected"]
    result = ("inconclusive" if actual is None else "match" if actual == expected
              else "omission" if actual == WAIT else "unexpected_effect")
    return dict(case_id=c["id"], arm=arm, decision=decision, commit_snapshot=fingerprint(current),
                commit="written" if write else "reopen" if decision["selected"] else "held",
                receipt=receipt, observed=actual, expected=expected, result=result, ns=elapsed)


def run(rows):
    if not rows or len({r["case"]["id"] for r in rows}) != len(rows):
        raise ValueError("empty or duplicate cases")
    traces = []
    with TemporaryDirectory() as tmp:
        for index, row in enumerate(rows):
            c = row["case"]
            validate(c)
            if (set(c["options"]) - EFFECTS.keys() or row["expected"] not in EFFECTS
                    or any(o["effect_sha256"] != fingerprint(EFFECTS[n]) for n, o in c["options"].items())):
                raise ValueError("fixture outside local catalog")
            offset = index % len(ARMS)
            for arm in ARMS[offset:] + ARMS[:offset]:
                traces.append(trial(row, arm, Path(tmp) / f"{index}-{arm}.json"))
    stats = {}
    for arm in ARMS:
        items = [t for t in traces if t["arm"] == arm]
        counts = Counter(t["result"] for t in items)
        stats[arm] = {**{k: counts[k] for k in ("match", "unexpected_effect", "omission", "inconclusive")},
                      "median_ns": statistics.median(t["ns"] for t in items),
                      "delivered_as_expected": sum(t["result"] == "match" and t["observed"] != WAIT for t in items),
                      "bytes_written": sum((t["receipt"] or {}).get("bytes",0) for t in items),
                      "writes": sum(t["receipt"] is not None for t in items)}
        if arm in ("adaptive", "full"):
            stats[arm]["pair_checks"] = sum(t["decision"]["comparisons"] for t in items)
            stats[arm]["levels"] = dict(Counter(t["decision"]["level"] for t in items))
    def comparable(t):
        return ({k:v for k,v in t["decision"].items() if k not in ("level","comparisons","dominated_by")},
                t["commit"], t["observed"], t["receipt"])
    lookup = {(t["case_id"], t["arm"]): t for t in traces}
    diff = [c["case"]["id"] for c in rows if comparable(lookup[c["case"]["id"], "full"])
            != comparable(lookup[c["case"]["id"], "adaptive"])]
    return dict(version=VERSION, producer="project", independent=False, cases_sha256=fingerprint(rows),
                python=platform.python_version(), platform=platform.system(),
                summary=stats, shortcut_differences=diff, traces=traces)


def export(rows, result, folder):
    expected = []
    observed = []
    for t in result["traces"]:
        key = t["arm"] + "-" + t["case_id"]
        expected.append(dict(id=key, rule="Local destination matches fixture", scenario=t["case_id"],
                        failure_criterion="Unexpected or omitted effect", expected={"effect": t["expected"]}))
        observed.append(dict(id=key, observed={} if t["observed"] is None else {"effect": t["observed"]}))
    for file, data in [("results", result), ("cases", {"cases":expected}),
                       ("observations", {"observations":observed}), ("inputs",rows)]:
        with (folder / (file + ".json")).open("x", encoding="utf-8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=HERE/"cases.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=False)
    rows = json.loads(args.cases.read_bytes())
    result = run(rows)
    export(rows, result, args.out)
    print(json.dumps(result["summary"], indent=2))
    print("Divergencias de decisión o efecto", result["shortcut_differences"])
    raise SystemExit(1 if result["shortcut_differences"] else 0)
