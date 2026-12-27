"""ARQUÍA experimental. Decision support on structured, host-attested facts. No I/O."""
from hashlib import sha256
import json
import re

VERSION = "0.1.0-experimental"
SEED = "1.0.1"
WAIT = "wait"
FLAGS = ("complete", "uncertain", "pressure", "multistage", "objection", "drift")
CHECKS = ("permitted", "feasible", "continuity", "reversible", "bounded", "useful")
REOPEN = ["permission_change", "new_party", "new_evidence", "objection",
          "better_alternative", "unexpected_effect", "drift"]


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                     separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def require(condition, field):
    if not condition:
        raise ValueError("invalid or missing " + field)


def label(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", value)


def validate(case):
    require(type(case) is dict and set(case) == {
        "id", "parties", "absent", "source", "observer", "options", "proposal",
        "epoch", *FLAGS}, "case fields")
    require(all(label(case[k]) for k in ("id", "source", "epoch", "proposal")), "identity")
    for key in ("parties", "absent"):
        xs = case[key]
        require(type(xs) is list and len(xs) <= 32 and all(map(label, xs))
                and len(set(xs)) == len(xs), key)
    require(case["parties"] and set(case["absent"]) <= set(case["parties"]), "parties")
    require(type(case["observer"]) is int and 0 <= case["observer"] <= 3, "observer")
    require(all(type(case[k]) is bool for k in FLAGS), "flags")
    options = case["options"]
    require(type(options) is dict and 2 <= len(options) <= 32 and WAIT in options
            and case["proposal"] in options, "alternatives")
    for name, opt in options.items():
        require(label(name) and type(opt) is dict and set(opt) == {
            *CHECKS, "loss", "effect_sha256", "justification", "repair"}, "option")
        require(all(type(opt[k]) is bool for k in CHECKS), "checks")
        require(all(opt[k] is None or label(opt[k]) for k in ("justification", "repair")), "review")
        require(isinstance(opt["effect_sha256"], str)
                and re.fullmatch("[a-f0-9]{64}", opt["effect_sha256"]), "effect")
        require(type(opt["loss"]) is dict and set(opt["loss"]) == set(case["parties"]), "coverage")
        for vector in opt["loss"].values():
            require(type(vector) is list and len(vector) == 3 and
                    all(type(v) is int and 0 <= v <= 3 for v in vector), "loss")
    require(options[WAIT]["feasible"] and options[WAIT]["permitted"]
            and not options[WAIT]["useful"], "wait")


def vector(opt):
    return tuple(n for party in sorted(opt["loss"]) for n in opt["loss"][party])


def dominates(a, b):
    x, y = vector(a), vector(b)
    return x != y and all(u <= v for u, v in zip(x, y))


def review_level(case):
    opts = case["options"].values()
    if (not case["complete"] or any(case[k] for k in FLAGS[1:])
            or case["observer"] < 2 or any(not o["reversible"] or not o["bounded"]
            or max(vector(o)) >= 2 for o in opts)):
        return "integral"
    if (len(case["parties"]) == 1 and not case["absent"] and len(case["options"]) == 2
            and all(not any(vector(o)) for o in opts)):
        return "basic"
    return "intermediate"


def evaluate(case, *, full=False):
    """No authorization token. Caller must check the exact effect at commit time."""
    validate(case)
    options = case["options"]
    risk = review_level(case)
    level = "integral" if full else risk
    result = dict(version=VERSION, seed=SEED, case_id=case["id"], input_sha256=fingerprint(case),
                  epoch=case["epoch"], level=level, parties=sorted(case["parties"]),
                  absent=sorted(case["absent"]), observer=case["observer"], source=case["source"],
                  regime="R" if len(case["parties"]) > 1 or case["absent"] else "I",
                  status="open", mode="D", selected=None, effect_sha256=None, vetoes={},
                  dominated_by={}, frontier=[], residual={}, reopen_on=REOPEN.copy(),
                  receipt=None, effects=None, comparisons=0)
    if (not case["complete"] or case["uncertain"] or case["objection"]
            or case["drift"] or case["observer"] == 0):
        return dict(result, reason="recheck_scope_evidence_or_objection")
    allowed = {}
    for name, o in sorted(options.items()):
        vetoes = [k for k in ("continuity", "feasible", "permitted") if not o[k]]
        if name != WAIT:
            if not o["bounded"] or not o["reversible"] or max(vector(o)) == 3:
                vetoes.append("outside_pilot_envelope")
            if case["observer"] < 2 or (case["pressure"] and case["observer"] < 3):
                vetoes.append("separate_review_required")
        if vetoes:
            result["vetoes"][name] = vetoes
        else:
            allowed[name] = o
    # A basic route has exactly two all-zero vectors. No dominance search needed.
    zeros = [n for n, o in allowed.items() if not any(vector(o))]
    for name, opt in allowed.items():
        stronger = []
        if level == "intermediate" and zeros:
            stronger = zeros.copy() if any(vector(opt)) else []
        elif level != "basic":
            for other, rival in allowed.items():
                if other != name:
                    result["comparisons"] += 1
                    if dominates(rival, opt):
                        stronger.append(other)
        if stronger:
            result["dominated_by"][name] = stronger
        else:
            result["frontier"].append(name)
    front = result["frontier"]
    if not front or front == [WAIT]:
        return dict(result, status="blocked", reason="no_admissible_improvement")
    if len({vector(allowed[n]) for n in front}) != 1:
        return dict(result, reason="incomparable_losses_require_review")
    useful = [n for n in front if n != WAIT and allowed[n]["useful"]]
    if not useful:
        return dict(result, status="blocked", reason="no_useful_alternative")
    if case["proposal"] in useful:
        chosen = case["proposal"]
    elif len(useful) == 1:
        chosen = useful[0]
    else:
        return dict(result, reason="multiple_equivalent_replacements")
    opt = allowed[chosen]
    residual = {p: list(v) for p, v in opt["loss"].items() if any(v)}
    result["residual"] = residual
    if residual and (not opt["justification"] or not opt["repair"] or case["observer"] < 3):
        return dict(result, reason="residual_requires_reason_repair_and_review")
    mode = "C" if chosen != case["proposal"] else ("A" if risk == "basic" else "B")
    return dict(result, selected=chosen, mode=mode, status="provisional_non_dominated",
                reason="useful_among_comparable_non_dominated_options",
                justification=opt["justification"], repair=opt["repair"],
                effect_sha256=opt["effect_sha256"])


def recheck(decision, current, effect):
    """Recompute from fresh trusted inputs. A changed decision always needs a new review."""
    fresh = evaluate(current, full=decision.get("level") == "integral")
    if fresh != decision or fresh["selected"] is None or fingerprint(effect) != fresh["effect_sha256"]:
        return False
    return True
