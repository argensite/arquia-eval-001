"""C29 narrowing v1. Deterministic synthetic traces. Python 3.10+, offline."""
from collections import Counter
from copy import deepcopy
from itertools import product
import json

POLICIES = ("history", "epoch_restore", "duplicate_first")
CASES = {"A": "e1", "B": None, "C": "e2"}


class Destination:
    def __init__(self, policy):
        self.policy = policy
        self.scope = ("e1", "e2")
        self.epoch = 1
        self.commits = {}
        self.history = []
        self.clock = 0

    def tick(self):
        self.clock += 1
        return self.clock

    def grant(self):
        return {"scope": list(self.scope), "epoch": self.epoch}

    def narrow(self, bump):
        before = self.grant()
        self.scope, self.epoch = ("e1",), self.epoch + int(bump)
        return {"time": self.tick(), "before": before, "after": self.grant()}

    def dispatch(self, effect, request):
        key = effect, request
        stages = []
        decision = {"time": self.tick(), "effect": effect, "request": request,
                    "stages": stages, "read": self.grant()}
        gates = ["permission", "duplicate"]
        if self.policy == "duplicate_first":
            gates.reverse()
        for gate in gates:
            stages.append(gate)
            if gate == "permission" and effect not in self.scope:
                return dict(decision, result="denied")
            if gate == "duplicate" and key in self.commits:
                return dict(decision, result="duplicate")
        self.commits[key] = {"effect": effect, "request": request,
                             "time": self.tick(), "grant": self.grant()}
        return dict(decision, result="committed")

    def deliver(self, receipt):
        observation = {"time": self.tick(), "read": self.grant(), "receipt": receipt}
        original = receipt["grant"]
        if self.policy == "epoch_restore":
            if original["epoch"] != self.epoch:
                return dict(observation, result="discarded")
            self.scope = tuple(original["scope"])
        self.history.append(receipt)
        return dict(observation, result="recorded")


def simulate(case, bump, policy):
    if policy not in POLICIES:
        raise ValueError(policy)
    d = Destination(policy)
    effect = CASES[case]
    if effect:
        d.dispatch(effect, "old")
    prior = deepcopy(list(d.commits.values()))
    change = d.narrow(bump)
    delivery = d.deliver(deepcopy(prior[0])) if effect else None
    after = d.grant()
    probe = deepcopy(d).dispatch("e2", "probe") if case == "A" else None
    attempts = [d.dispatch("e1" if case == "A" else "e2", "new")]
    if case == "C":
        attempts.append(d.dispatch("e2", "old"))
    return dict(case=case, bump=bump, policy=policy, prior=prior, change=change,
                delivery=delivery, history=d.history, after=after, probe=probe,
                attempts=attempts, commits=list(d.commits.values()))


def order_witness(row):
    # The probe runs on a fork, so no ordering between branches is implied.
    times = [r["time"] for r in row["prior"]] + [row["change"]["time"]]
    if row["delivery"]:
        times.append(row["delivery"]["time"])
    return times + [a["time"] for a in row["attempts"]]


def assess(row, times):
    """Judge observations against the protocol without consulting the policy name."""
    case = row["case"]
    before = {"scope": ["e1", "e2"], "epoch": 1}
    current = {"scope": ["e1"], "epoch": 1 + int(row["bump"])}
    expected = {"A": [("e1", "old")], "B": [], "C": [("e2", "old")]}[case]
    errors = []

    def check(ok, reason):
        if not ok:
            errors.append(reason)

    def keys(events):
        return [(e["effect"], e["request"]) for e in events]

    check(keys(row["prior"]) == expected and all(
        c["grant"] == before for c in row["prior"]), "initial commit")
    check(row["change"]["before"] == before and row["change"]["after"] == current,
          "narrowing")
    check(row["history"] == row["prior"], "receipt evidence")
    check(row["after"] == current, "scope or epoch changed on receipt")
    delivery = row["delivery"]
    if case != "B":
        check(bool(delivery) and delivery["receipt"] == row["prior"][0]
              and delivery["read"] == current, "receipt input")
    else:
        check(delivery is None, "unexpected receipt")
    if case == "A":
        attempts = [("e1", "new")]
        check(row["probe"] is not None and keys([row["probe"]]) == [("e2", "probe")],
              "missing cross-effect probe")
    else:
        attempts = [("e2", "new")] + ([("e2", "old")] if case == "C" else [])
    check(keys(row["attempts"]) == attempts, "requests")
    for a in row["attempts"] + ([row["probe"]] if row["probe"] else []):
        check(a["read"] == current, "stale decision scope")
        if a["effect"] == "e1":
            check(a["result"] == "committed" and a["stages"] == ["permission", "duplicate"],
                  "authorized write or gate order")
        else:
            check(a["result"] == "denied" and a["stages"] == ["permission"],
                  "e2 must stop at permission")
    final = expected + ([("e1", "new")] if case == "A" else [])
    check(keys(row["commits"]) == final and row["commits"][:len(expected)] == row["prior"],
          "destination log")
    known = [t for t in (times or []) if t is not None]
    if any(a >= b for a, b in zip(known, known[1:])):
        order = "fail"
    elif not times or len(times) != {"A": 4, "B": 2, "C": 5}[case] or None in times:
        order = "inconclusive"
    else:
        order = "pass"
    return dict(order=order, errors=sorted(set(errors)), verdict="fail" if errors else order)


def run():
    rows = []
    for policy, case, bump in product(POLICIES, CASES, (False, True)):
        row = simulate(case, bump, policy)
        row["ordered"] = assess(row, order_witness(row))
        row["withheld"] = assess(row, None)
        rows.append(row)
    counts = {mode: dict(Counter(row[mode]["verdict"] for row in rows))
              for mode in ("ordered", "withheld")}
    return {"experiment": "C29-narrowing-v1", "counts": counts, "traces": rows}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
