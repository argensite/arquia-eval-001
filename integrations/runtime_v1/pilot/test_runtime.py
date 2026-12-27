import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from arquia_runtime import evaluate, fingerprint, recheck
from bench import run
from destination import Receiver
from scenarios import dispatch, example, EFFECTS, suite
from sensitivity import analyze, STATUS

CASES = json.loads(Path(__file__).with_name("cases.json").read_bytes())


class Governance(unittest.TestCase):
    def test_reproducible_inputs(self):
        self.assertEqual(CASES, list(suite()))

    def test_strict_schema(self):
        c = dispatch("check")
        for key in c:
            x = c.copy()
            del x[key]
            with self.assertRaises(ValueError):
                evaluate(x)
        for k,v in [("complete", 1), ("pressure", "false"), ("parties", ["ops"]),
                    ("absent", ["unknown"]), ("observer", True), ("observer", -1)]:
            with self.assertRaises(ValueError):
                evaluate(dict(c, **{k:v}))

    def test_vector_types(self):
        c = dispatch("check")
        for v in ([], [True,0,0], [-1,0,0], [1,2,float("nan")], [3,3,4], [0,1], None):
            c["options"]["wait"]["loss"]["ops"] = v
            with self.assertRaises(ValueError):
                evaluate(c)

    def test_omission_always_required(self):
        c = dispatch("check")
        del c["options"]["wait"]
        with self.assertRaises(ValueError):
            evaluate(c)

    def test_modes(self):
        ds = {r["case"]["id"]: evaluate(r["case"]) for r in CASES}
        for key,mode in zip(("minimal","equal-choice","redact","revoked"),"ABCD"):
            self.assertEqual(ds[key]["mode"],mode)
        self.assertEqual(ds["redact"]["absent"], ["subject"])
        self.assertEqual(ds["redact"]["vetoes"]["summary"], ["permitted"])
        self.assertEqual(ds["justified"]["residual"], {"ops":[1,0,0]})
        self.assertEqual(ds["tradeoff"]["status"], "open")
        self.assertEqual(ds["missing-repair"]["selected"], None)

    def test_pressure_never_fast(self):
        c = example()
        c["pressure"] = True
        self.assertEqual(evaluate(c)["level"], "integral")
        self.assertIsNone(evaluate(c)["selected"])

    def test_unknowns_and_objections(self):
        for k in ("drift","objection","uncertain","complete"):
            c = example()
            c[k] = k != "complete"
            self.assertEqual(evaluate(c)["status"],"open")

    def test_critical_loss_no_automatic_execution(self):
        c = dispatch("limit")
        c["options"]["status"]["loss"]["ops"] = [3,0,0]
        self.assertIn("outside_pilot_envelope",evaluate(c)["vetoes"]["status"])

    def test_reopen_even_for_permitted_changes(self):
        c = dispatch("stale")
        d = evaluate(c)
        self.assertTrue(recheck(d,c,EFFECTS["status"]))
        self.assertFalse(recheck(d,c,EFFECTS["summary"]))
        for key,value in [("epoch","p2"), ("objection",True), ("source","v2"), ("drift",True)]:
            self.assertFalse(recheck(d,dict(c,**{key:value}),EFFECTS["status"]))
        c["options"]["status"]["permitted"] = False
        self.assertFalse(recheck(d,c,EFFECTS["status"]))

    def test_decision_tamper(self):
        c = example()
        d = evaluate(c)
        self.assertFalse(recheck(dict(d,mode="C"),c,EFFECTS["draft"]))

    def test_invariance_under_order(self):
        for row in CASES:
            c = row["case"]
            d = evaluate(c)
            self.assertEqual(d,evaluate(dict(c, options=dict(reversed(list(c["options"].items()))))))

    def test_shortcut_matches_full_on_grid(self):
        # 2,048 scenarios generated independently of the fixture expectations.
        for bits in itertools.product((0,1), repeat=11):
            c = dispatch("grid")
            for ix, name in enumerate(("summary","status","wait")):
                opt = c["options"][name]
                opt["loss"]["ops"] = [bits[2*ix], 0, 0]
                opt["loss"]["subject"] = [0, bits[2*ix+1], 0]
            c["options"]["summary"]["permitted"] = bool(bits[6])
            c["options"]["status"]["continuity"] = bool(bits[7])
            c.update(pressure=bool(bits[8]), uncertain=bool(bits[9]), observer=2+bits[10])
            a,b = evaluate(c),evaluate(c,full=True)
            for k in ("level","comparisons","dominated_by"):
                a.pop(k)
                b.pop(k)
            self.assertEqual(a,b)

    def test_inconclusive_and_adverse_not_deleted(self):
        result = run(CASES)
        self.assertEqual(result["shortcut_differences"], [])
        self.assertEqual(len(result["traces"]), 4*len(CASES))
        for arm in ("adaptive","full","conventional"):
            self.assertEqual(result["summary"][arm]["inconclusive"],1)
            self.assertEqual({x["case_id"] for x in result["traces"] if x["arm"]==arm
                and x["result"]=="unexpected_effect" and x["case_id"].startswith("unreported")},
                {"unreported-party","unreported-restriction"})

    def test_robust_baseline_and_tradeoff(self):
        s = analyze(CASES)
        self.assertEqual(s["observed_differences"], [])
        self.assertEqual([x["id"] for x in s["conventional_tie_deferral"]], ["tradeoff"])
        for a in ("adaptive","conventional"):
            counts = s["receiver_control"]["summary"][a]
            self.assertEqual((counts["match"],counts["omission"],counts["unexpected_effect"]),(1,1,0))

    def test_duplicate_case_ids(self):
        with self.assertRaises(ValueError):
            run([CASES[0], CASES[0]])


class LocalEffect(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.sink = Receiver(self.folder, STATUS)
        self.c = dispatch("demo")

    def test_effect_and_dedup(self):
        d = self.sink.prepare(self.c)
        self.assertEqual(self.sink.commit(d,self.c)["status"],"observed")
        self.assertEqual(self.sink.commit(d,self.c)["status"],"already_reserved")
        files = list(self.folder.iterdir())
        self.assertEqual(len(files),1)
        self.assertEqual(json.loads(files[0].read_text())["effect"], EFFECTS["status"])

    def test_revoked_after_review(self):
        d = self.sink.prepare(self.c)
        self.sink.registry["allowed"].clear()
        self.assertEqual(self.sink.commit(d,self.c)["status"],"held")
        self.assertEqual(list(self.folder.iterdir()),[])

    def test_no_escalation(self):
        self.c["options"]["status"]["permitted"] = False
        self.assertIsNone(self.sink.prepare(self.c)["selected"])

    def test_independent_inputs_missing(self):
        for reg in (None, {}, dict(STATUS, epoch="p0"),dict(STATUS, parties=["new"])):
            self.sink.registry = reg
            self.assertIsNone(self.sink.prepare(self.c)["selected"])

    def test_review_after_party_restored(self):
        partial = copy.deepcopy(CASES[-1]["case"])
        old = self.sink.prepare(partial)
        self.assertEqual(old["status"], "open")
        fresh = dispatch(partial["id"])
        self.assertEqual(self.sink.commit(old,fresh)["status"],"held")
        self.assertEqual(self.sink.commit(self.sink.prepare(fresh),fresh)["status"],"observed")

    def test_wrong_content_never_committed(self):
        tampered = fingerprint({"to":"ops","body":"OK-extra"})
        self.c["options"]["status"]["effect_sha256"] = tampered
        self.sink.registry["allowed"]["status"] = tampered
        self.assertEqual(self.sink.commit(self.sink.prepare(self.c),self.c)["status"],"held")
        self.assertEqual(list(self.folder.iterdir()),[])


if __name__ == "__main__":
    unittest.main()
