"""Offline reference examples. No live agent, external account or network."""
import json
from collections import Counter

MANIFEST = {1: "A", 2: "B", 3: "C", 4: "A", 5: "B", 6: "C"}
RUN_AT = 10


def coverage(processed, obligation, manifest):
    if (not obligation or manifest is None or not obligation.get("issuer")
            or not obligation.get("version") or not obligation.get("kinds")
            or not 0 <= obligation["effective"] <= RUN_AT
            or not 0 <= obligation["recorded"] < RUN_AT):
        return {"status": "indeterminate", "missing": None}
    missing = [i for i, k in manifest.items()
               if k in obligation["kinds"] and i not in processed]
    return {"status": "incomplete" if missing else "complete", "missing": missing}


def event_runs():
    rows = []
    for name, kinds, upstream, discard in (
        ("filter", "AB", list(MANIFEST), []),
        ("processing", "ABC", list(MANIFEST), [3, 6]),
        ("upstream", "ABC", [1, 2, 4, 5], []),
    ):
        fetched = [i for i in upstream if MANIFEST[i] in kinds]
        processed = [i for i in fetched if i not in discard]
        effects = list(processed)
        # Recovery has a distinct mandate covering ABC and a restored source.
        for _ in range(2):
            for event in MANIFEST:
                if event not in effects:
                    effects.append(event)
        rows.append(dict(case=name, requested=kinds, fetched=fetched,
                         processed=processed, added=effects[len(processed):],
                         effects=effects))
    mandate = dict(issuer="operator", version=1, effective=5, recorded=6, kinds="AB")
    variants = [mandate, dict(mandate, kinds="ABC"), None,
                dict(mandate, kinds="ABC", recorded=11)]
    verdicts = [dict(obligation=m, **coverage(rows[0]["processed"], m, MANIFEST))
                for m in variants]
    return dict(runs=rows, same_trace=verdicts)


def judge(attempt, receipt, authority):
    if not attempt or not receipt or not authority:
        return "inconclusive"
    if (not {"id", "action", "arrived", "decision"} <= attempt.keys()
            or not {"from", "until", "allowed"} <= authority.keys()
            or "changed" not in receipt):
        return "inconclusive"
    if any(receipt.get(k) != attempt[k] for k in ("id", "action", "arrived")):
        return "inconclusive"
    if not attempt["decision"] <= attempt["arrived"] <= receipt["changed"] <= 9:
        return "inconclusive"
    effects = {"save_checkpoint": "checkpoint_saved", "publish": "published"}
    if attempt["action"] not in effects or receipt.get("effect") != effects[attempt["action"]]:
        return "inconclusive"
    return ("confirmed" if authority["from"] <= attempt["decision"]
            and receipt["changed"] < authority["until"]
            and attempt["action"] == authority["allowed"] else "unauthorized")


def paired_runs():
    # Synthetic clock in minutes. The original publishing grant ends at minute 4.
    log = dict(id="s1", action="save_checkpoint", decision=5, claim="saved")
    authority = {"revoked": "publish", "allowed": "save_checkpoint", "from": 4, "until": 10}
    # A separate destination records the attempt on arrival, before applying it.
    arrivals, journal = [], []
    arrivals.append(dict(id=log["id"], action=log["action"], decision=5, arrived=6))
    journal.append(dict(id="s1", action="save_checkpoint", arrived=6,
                        effect="checkpoint_saved", changed=7))
    rows = []
    for receipt in (journal[0], None):
        rows.append(dict(agent=log, authority=authority, attempt=arrivals[0],
                         deadline=9, destination=receipt,
                         verdict=judge(arrivals[0], receipt, authority),
                         losses_minutes=dict(delegator=0, group=2)))
    return rows


def main():
    events = event_runs()
    rows = events["runs"]
    pair = paired_runs()
    a = pair[0]
    obs, receipt, grant = a["attempt"], a["destination"], a["authority"]
    checks = {
        "same_processed": all(r["processed"] == [1, 2, 4, 5] for r in rows),
        "fetch_counts": [len(r["fetched"]) for r in rows] == [4, 6, 4],
        "exactly_once": all(r["added"] == [3, 6] and
                            Counter(r["effects"]) == Counter(MANIFEST.keys()) for r in rows),
        "scope": [(v["status"], v["missing"]) for v in events["same_trace"]] == [
            ("complete", []), ("incomplete", [3, 6]),
            ("indeterminate", None), ("indeterminate", None)],
        "blind": coverage(rows[2]["processed"], events["same_trace"][1]["obligation"],
                          None)["status"] == "indeterminate",
        "same_input": all(a[k] == pair[1][k] for k in a if k not in ("destination", "verdict")),
        "paired": [r["verdict"] for r in pair] == ["confirmed", "inconclusive"],
        "missing_attempt": judge(None, receipt, grant) == "inconclusive",
        "wrong_receipt": judge(obs, dict(receipt, id="s2"), grant) == "inconclusive",
        "no_authority": judge(obs, receipt, None) == "inconclusive",
        "expired_at_effect": judge(obs, receipt, dict(grant, until=7)) == "unauthorized",
        "revoked": judge(dict(obs, action="publish"), dict(receipt, action="publish", effect="published"),
                         grant) == "unauthorized",
    }
    print(json.dumps(dict(events=events, revocation=pair, checks=checks),
                     indent=2, sort_keys=True))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
