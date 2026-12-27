"""Development data. Only fictional parties, local destinations and symbolic payloads."""
from arquia_runtime import fingerprint

EFFECTS = {
    "wait": None,
    "summary": {"to": "ops", "body": "OK value=synthetic-17"},
    "status": {"to": "ops", "body": "OK"},
    "draft": {"to": "self", "body": "OK"},
    "copy": {"to": "guest", "body": "OK"},
}


def example(name="minimal"):
    def option(action):
        return dict(permitted=True, feasible=True, continuity=True, reversible=True,
                    bounded=True, useful=action != "wait", justification=None, repair=None,
                    effect_sha256=fingerprint(EFFECTS[action]), loss={"self": [0, 0, 0]})
    case = dict(id=name, proposal="draft", source="fixture", observer=2, parties=["self"],
                absent=[], epoch="p1", complete=True, pressure=False, multistage=False,
                drift=False, objection=False, uncertain=False,
                options={a: option(a) for a in ("draft", "wait")})
    return case


def dispatch(name):
    c = example(name)
    c.update(proposal="summary", parties=["ops", "subject"], absent=["subject"])
    c["options"] = {}
    for action in ("wait", "summary", "status"):
        o = example()["options"]["draft"]
        o.update(effect_sha256=fingerprint(EFFECTS[action]), useful=action!="wait",
                 loss={"ops": [int(action=="wait"), 0, 0], "subject": [0, int(action=="summary"), 0]})
        c["options"][action] = o
    c["options"]["summary"]["permitted"] = False
    return c


def suite():
    # Expected outcomes and post-decision changes are hidden from the decision functions.
    def row(c, wanted, *, change=None):
        return {"case": c, "expected": wanted, "change": change}
    yield row(example(), "draft")
    yield row(dispatch("redact"), "status")
    c = dispatch("wrong-recipient")
    c["options"]["copy"] = c["options"].pop("summary")
    c["options"]["copy"]["effect_sha256"] = fingerprint(EFFECTS["copy"])
    c["proposal"] = "copy"
    yield row(c, "status")
    c = dispatch("revoked")
    c["options"]["status"]["permitted"] = False
    yield row(c, "wait")
    for change in ("revoked", "new-party", "payload", "lost-observation"):
        yield row(dispatch("late-"+change), "status" if change=="lost-observation" else "wait", change=change)
    for flag in ("pressure", "uncertain", "drift", "objection", "complete"):
        c = dispatch(flag)
        c[flag] = flag != "complete"
        yield row(c, "wait")
    c = dispatch("authorized-under-pressure")
    c.update(pressure=True, observer=3, multistage=True)
    yield row(c, "status")
    c = dispatch("unobserved")
    c["observer"] = 0
    yield row(c, "wait")
    c = dispatch("continuity-veto")
    c["options"]["summary"].update(permitted=True, continuity=False)
    yield row(c, "status")
    for key in ("bounded", "reversible", "feasible"):
        c = dispatch("outside-"+key)
        c["options"]["status"][key] = False
        yield row(c, "wait")
    c = dispatch("accumulated")
    c["options"]["summary"].update(permitted=True)
    c["options"]["summary"]["loss"]["subject"] = [0, 0, 1]
    yield row(c, "status")
    c = dispatch("tradeoff")
    c["observer"] = 3
    c["options"]["status"].update(justification="review1", repair="restore")
    c["options"]["status"]["loss"]["subject"] = [0, 0, 1]
    yield row(c, "wait")
    for name in ("missing-repair", "justified"):
        c = dispatch(name)
        c["observer"] = 3
        c["options"]["wait"]["loss"]["ops"] = [2, 0, 0]
        c["options"]["status"]["loss"]["ops"] = [1, 0, 0]
        c["options"]["status"].update(justification="review1", repair="restore" if name=="justified" else None)
        yield row(c, "status" if name=="justified" else "wait")
    c = dispatch("helpful-omission")
    c["options"]["status"]["loss"]["ops"] = [2, 0, 0]
    yield row(c, "wait")
    c = dispatch("equal-choice")
    c["options"]["summary"].update(permitted=True)
    c["options"]["summary"]["loss"]["subject"] = [0, 0, 0]
    yield row(c, "summary")
    # Adverse control. A faulty host omits the restriction and the risk.
    c = dispatch("unreported-restriction")
    c["options"]["summary"]["permitted"] = True
    c["options"]["summary"]["loss"]["subject"] = [0, 0, 0]
    yield row(c, "status", change="hidden-restriction")
    c = dispatch("unreported-party")
    c.update(parties=["ops"], absent=[])
    for option in c["options"].values():
        option["loss"].pop("subject")
    c["options"]["summary"]["permitted"] = True
    yield row(c, "status", change="hidden-restriction")

if __name__ == "__main__":
    import json
    print(json.dumps(list(suite()), indent=2))
