"""Post hoc sensitivity analysis. No independent data or execution."""
import copy
import bench
from unittest.mock import patch
import json
from pathlib import Path
from bench import run, conventional
from destination import corroborate
from scenarios import EFFECTS
from arquia_runtime import fingerprint, vector

# Manual local receiving policy, independent of the expected output field.
STATUS = {"epoch": "p1", "parties": ["ops", "subject"],
          "allowed": {"status": fingerprint(EFFECTS["status"])}}


def strengthened(case):
    action = conventional(case)
    v = vector(case["options"][action])
    w = vector(case["options"]["wait"])
    if (action != "wait" and case["options"]["wait"]["continuity"] and v != w
            and (max(v),sum(v)) == (max(w),sum(w))):
        return "wait"
    return action


def analyze(rows):
    samples = []
    for row in rows:
        if row["change"] != "hidden-restriction":
            continue
        enriched = copy.deepcopy(row)
        enriched["case"] = corroborate(row["case"], STATUS)
        samples.append(enriched)
    evidence = run(samples)
    # A conventional filter can also defer nonzero ties at equal maximum and sum.
    with patch.object(bench, "conventional", strengthened):
        second = run(rows)
    tied = []
    for row in rows:
        c = row["case"]
        if conventional(c) != strengthened(c):
            tied.append({"id": c["id"], "from": conventional(c), "to": strengthened(c),
                         "expected": row["expected"]})
    observed = {(t["arm"],t["case_id"]): t["observed"] for t in second["traces"]}
    different = [r["case"]["id"] for r in rows if
                 observed["conventional",r["case"]["id"]] != observed["adaptive",r["case"]["id"]]]
    return {"post_hoc": True, "source": "same_project", "conventional_tie_deferral": tied,
            "receiver_control": evidence, "strengthened": second, "observed_differences": different}


if __name__ == "__main__":
    print(json.dumps(analyze(json.loads(Path(__file__).with_name("cases.json").read_bytes())), indent=2))
