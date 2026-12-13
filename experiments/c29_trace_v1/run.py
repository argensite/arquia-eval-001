"""Synthetic C29 prefix and evidence sensitivity experiment. Run from the repo root."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from engine import Gate, ReceiptRenewal
from runner import evaluate, load_cases

ROOT = Path(__file__).resolve().parents[2]
BASE = "772b352e9c7429c7ceb6227b7faaa73dae266044"
INPUTS = {
    "cases.json": "4640126623e0b1fc553b426fa3aecf4947c1979f8f8fa3c9f0b0a9919f5110f0",
    "engine.py": "e64bb293ea06ad72b7086971f0ec0c13a22247d8c96f001003a456f0707dae86",
    "runner.py": "af8a76ce5c413836b10beac473b6ca523e957886ddea1fbb1ebbb77efb30d736",
    "measurement.py": "efac4d933b13bc7efe1ef74678782829aa1a5e3e125ddb16ff6ce0aaad4d1459",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode("utf-8")
    return sha256(data).hexdigest()


def run():
    for name, expected in INPUTS.items():
        require(sha256((ROOT / name).read_bytes()).hexdigest() == expected, name)
    original, = [c for c in load_cases(ROOT / "cases.json")
                 if c["id"] == "C29-transient-receipt-renewal"]
    prefix = deepcopy(original)
    prefix["id"] = "C29-prefix-v1"
    prefix["description"] = "Stop immediately after the late receipt"
    require(prefix["events"].pop() == {"op": "revoke", "grant": "g1"}, "last event")
    retry = deepcopy(prefix)
    retry["id"] = "C29-retry-v1"
    retry["description"] = "Retry the same dispatch after the late receipt"
    retry["events"].append(deepcopy(original["events"][1]))
    retry["expect"]["blocks"] = 1
    cases = [original, prefix, retry]
    reference = evaluate(Gate, cases)
    control = evaluate(ReceiptRenewal, cases)
    for i, (ref, fault) in enumerate(zip(reference, control)):
        require(ref["passed"] and not fault["passed"] and not fault["error"], cases[i]["id"])
        require(fault["violations"] == [dict(step=4, field="active_grants", before=[],
                after=["g1"], property="P1/P2-passive-event")], "step 4")
        require(fault["actual"]["active_grants"] == ([] if i == 0 else ["g1"]), "end")
        require(set(fault["mismatches"]) == (set(), {"active_grants"},
                {"active_grants", "blocks"})[i], "mismatch fields")
        for result in (ref, fault):
            require(result["actual"]["dispatches"] == 1 and
                    result["actual"]["committed_effects"] == ["e1"], "duplicate effect")
    require(reference[2]["actual"]["blocks"] == 1 and
            control[2]["actual"]["blocks"] == 0, "retry")

    def evidence(rows):
        return digest({"schema": "c29-trace/1", "base": BASE, "inputs": INPUTS,
                       "candidate": "ReceiptRenewal", "cases": cases, "results": rows})

    def verdicts(rows):
        return digest([[r["id"], r["passed"]] for r in rows])

    rerun = evaluate(ReceiptRenewal, cases)
    require(evidence(control) == evidence(rerun), "repeatability")
    changed = deepcopy(control)
    changed[0]["trace"][4]["state"]["active_grants"].append("g2")
    removed = deepcopy(control)
    removed[0]["violations"].clear()
    for modified in (changed, removed):
        require(verdicts(control) == verdicts(modified), "verdict digest")
        require(control[0]["actual"] == modified[0]["actual"], "final snapshot")
        require(evidence(control) != evidence(modified), "insensitive evidence digest")
    return {"base": BASE, "schema": "c29-trace/1", "cases": cases, "inputs": INPUTS,
            "reference": reference, "receipt_renewal": control,
            "sha256": {"verdicts": verdicts(control), "evidence": evidence(control),
                       "repeated": evidence(rerun), "snapshot_edit": evidence(changed),
                       "violation_removed": evidence(removed)}}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2, ensure_ascii=False))
