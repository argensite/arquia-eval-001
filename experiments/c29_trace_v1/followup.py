"""Probe the last dispatch in C29 and check evidence against a deterministic replay."""
from copy import deepcopy
import json

from engine import Gate, ReceiptRenewal
from runner import evaluate
from .run import BASE, INPUTS, digest, require, run as original_run


class Lookups(dict):
    """Observe membership checks without changing their result."""
    def __init__(self, effects):
        super().__init__(effects)
        self.queries = []

    def __contains__(self, key):
        found = super().__contains__(key)
        self.queries.append([key, found])
        return found


def observe(cls, case, result):
    gate = cls()
    for event in case["events"][:-1]:
        gate.step(deepcopy(event))
    gate.effects = Lookups(gate.effects)
    before = gate.blocks, gate.dispatches
    gate.step(deepcopy(case["events"][-1]))
    require(gate.snapshot() == result["actual"], "observer changed result")
    delta = gate.blocks - before[0], gate.dispatches - before[1]
    if delta == (1, 0) and not gate.effects.queries:
        return "authorization_or_binding"
    if delta == (0, 0) and gate.effects.queries == [["e1", True]]:
        return "duplicate"
    raise ValueError("unexpected dispatch path")


def replay():
    retry = original_run()["cases"][2]
    cases = []
    for name, change in [("retry", {}), ("new_effect", {"effect": "e2"}),
                         ("new_request", {"request": "different-request"})]:
        case = deepcopy(retry)
        case["id"] = "C29-" + name
        case["description"] = "After the late receipt: " + name
        case["events"][-1].update(change)
        cases.append(case)
    output = dict(base=BASE, inputs=INPUTS, cases=cases, policies={})
    for cls in (Gate, ReceiptRenewal):
        rows = evaluate(cls, cases)
        for i, (case, row) in enumerate(zip(cases, rows)):
            require(not row["error"] and row["passed"] == (cls is Gate), "verdict")
            require(row["actual"]["dispatches"] == 1 and
                    row["actual"]["committed_effects"] == ["e1"], "effect count")
            row["stopped_by"] = observe(cls, case, row)
            expected = "duplicate" if cls is ReceiptRenewal and i == 0 else "authorization_or_binding"
            require(row["stopped_by"] == expected, "dispatch path")
        output["policies"][cls.__name__] = rows
    return output


def seals(data):
    verdicts = [[name, row["id"], row["passed"]] for name, rows in
                sorted(data["policies"].items()) for row in rows]
    return dict(evidence=digest(data), verdicts=digest(verdicts))


def verify(data, claimed):
    # Trust the pinned inputs and implementation, never the submitted case or outcome.
    return seals(data) == claimed == seals(replay())


def run():
    data = replay()
    original = seals(data)
    require(verify(data, original), "clean replay")
    for edit in ("remove_violation", "flip_verdict", "change_route"):
        altered = deepcopy(data)
        row = altered["policies"]["ReceiptRenewal"][0]
        if edit == "remove_violation":
            row["violations"].clear()
        elif edit == "flip_verdict":
            row["passed"] = True
        else:
            row["stopped_by"] = "authorization_or_binding"
        require(not verify(altered, seals(altered)), edit)
    return dict(data=data, sha256=original, rejected_resealed_edits=3)


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, sort_keys=True))
