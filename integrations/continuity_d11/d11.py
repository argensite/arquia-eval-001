"""Only data visible at the decision boundary. Preserve the D10 proposal for audit."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'causal_capacity'))
import continuity


def exposure(plan, queue, registry):
    relief, load = [0]*8, [0]*3
    for key, worker in plan:
        owner, other, _ = registry[key]
        relief[owner] += queue[key]['cost']
        if other is not None:
            relief[other] += queue[key]['cost']
        load[worker] += queue[key]['units']
    return relief, load


def decide(tick, queue, history, t, registry, loss, visits, effort, served):
    choices, rows = continuity.decide(tick, queue, history, t, registry, loss, visits, effort, served)
    base = choices['reinforced']
    proposal = choices['legacy'] = choices['candidate']
    guaranteed, reserved = exposure(base, queue, registry)
    for row in rows:
        relief, load = exposure(row['now'], queue, registry)
        at_risk = [i for i, (x, y) in enumerate(zip(relief, guaranteed)) if x < y]
        objections = [('interruption', i) for i in at_risk]
        if load != reserved:
            objections.append(('staff_continuity', load))
        row.update(relief=relief, current_load=load, veto=objections)
        row['objections'].extend(objections)
        if row['now'] == proposal and objections:
            choices['candidate'] = base
    return choices, rows
