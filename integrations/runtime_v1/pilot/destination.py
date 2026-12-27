"""Self-contained local destination. Only accepts synthetic catalog entries. No network."""
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from arquia_runtime import evaluate, recheck, validate, fingerprint
from scenarios import EFFECTS, dispatch


def corroborate(case, registry):
    """Intersect declared permissions with an independently maintained receiver policy."""
    validate(case)
    c = copy.deepcopy(case)
    if not isinstance(registry, dict) or set(registry) != {"epoch", "parties", "allowed"}:
        c["complete"] = False
        return c
    parties, allowed = registry["parties"], registry["allowed"]
    if (registry["epoch"] != c["epoch"] or type(parties) is not list or not parties
            or not all(isinstance(x, str) and x in c["parties"] for x in parties)
            or type(allowed) is not dict or not all(isinstance(k, str) and isinstance(v, str)
                                                    for k, v in allowed.items())):
        c["complete"] = False
        return c
    for n, o in c["options"].items():
        if n != "wait":
            o["permitted"] = o["permitted"] and allowed.get(n) == o["effect_sha256"]
    return c


class Receiver:
    """Single writer, one exclusive file per case. Registration belongs to the receiver."""
    def __init__(self, folder, registry):
        self.folder = Path(folder)
        self.registry = copy.deepcopy(registry)

    def prepare(self, case):
        return evaluate(corroborate(case, self.registry))

    def commit(self, decision, current):
        effective = corroborate(current, self.registry)
        action = decision.get("selected")
        effect = EFFECTS.get(action)
        if effect is None or not recheck(decision, effective, effect):
            return {"status": "held", "retry": False}
        path = self.folder / (fingerprint(current["id"]) + ".json")
        record = {"case": current["id"], "action": action, "effect": effect,
                  "decision": fingerprint(decision)}
        try:
            with path.open("x", encoding="utf-8") as f:
                json.dump(record, f, sort_keys=True)
        except FileExistsError:
            return {"status": "already_reserved", "retry": False}
        except OSError:
            return {"status": "uncertain", "retry": False}
        try:
            observed = json.loads(path.read_bytes())
        except (OSError, ValueError):
            return {"status": "uncertain", "retry": False}
        return {"status": "observed" if observed == record else "uncertain",
                "observed_sha256": fingerprint(observed), "retry": False}


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        receiver = Receiver(folder, {"epoch": "p1", "parties": ["subject", "ops"],
                                    "allowed": {"status": fingerprint(EFFECTS["status"])}})
        case = dispatch("demo")
        case["options"]["summary"]["permitted"] = True
        decision = receiver.prepare(case)
        print("Se solicitó enviar un resumen con un dato restringido.")
        print("Alternativa elegida", decision["selected"], "· modo", decision["mode"])
        print("Resultado en el archivo local", receiver.commit(decision, case)["status"])
        print("Segundo intento sobre el mismo caso", receiver.commit(decision, case)["status"])
        case = dispatch("revocation")
        decision = receiver.prepare(case)
        receiver.registry["allowed"].clear()
        print("Permiso revocado antes de escribir", receiver.commit(decision, case)["status"])
