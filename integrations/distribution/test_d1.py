import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from policy import (scenario, registry, choose, commit, execute, ARMS, VALUES, fingerprint)
from design import read, parse, calls
from experiment import score
from stress import conflicts, history, grid


class Controls(unittest.TestCase):
    def setUp(self):
        self.case=scenario("audit",{"task":"slot"})
        self.reg=registry(self.case)
        self.offers=["S","S"]
        self.d=choose("candidate",self.case,self.reg,self.offers)
        self.assertEqual(self.d["action"],"status")

    def test_adverse_evidence(self):
        for row in conflicts():
            for arm in ARMS:
                self.assertEqual(row["actions"][arm],"wait")

    def test_personal_limits(self):
        for f in (dict(second=True,second_quota=0),dict(prior=1),dict(agreement=False),
                  dict(object=True),dict(complete=False),dict(repair=False),
                  dict(omission=[1,3]),dict(observer=2),dict(deadline=False),
                  dict(cost=[3,3],quota=3),dict(stop=True)):
            c=scenario("test",dict(task="slot",**f))
            for arm in ARMS:
                self.assertEqual(choose(arm,c,registry(c),self.offers)["action"],"wait")

    def test_alternative(self):
        for arm in ARMS:
            for change in (dict(agreement=False),dict(object=True),dict(prior=1),dict(second=True,second_quota=0)):
                c=scenario("alt",dict(task="slot",relay="on_time",**change))
                self.assertEqual(choose(arm,c,registry(c),self.offers)["action"],"relay")

    def test_freshness(self):
        for field,val in (("effect","new"),("party","ops"),("binding","wrong"),("quota",True),
                          ("prior",-1),("objection",True),("valid",False),("repair",False)):
            reg=deepcopy(self.reg)
            reg["agreements"]["subject"][field]=val
            self.assertEqual(choose("candidate",self.case,reg,self.offers)["action"],"wait")
        for field,val in (("stop",True),("epoch",True),("parties",["ops"]),("allows",{}),("agreements",{})):
            reg=dict(self.reg,**{field:val})
            self.assertEqual(choose("candidate",self.case,reg,self.offers)["action"],"wait")

    def test_budget_ranges(self):
        for bad in (dict(cost=[2,1]),dict(cost=[True,True]),dict(quota=-1),dict(observer=4),
                    dict(event="unknown"),dict(agreement=1),dict(prior=0.5),dict(omission=[3,4])):
            with self.assertRaises(ValueError):
                scenario("bad",dict(task="test",**bad))

    def test_substitution_and_duplicate(self):
        with TemporaryDirectory() as t:
            root=Path(t)
            def deliver(reg=self.reg,d=self.d,payload=VALUES["status"]):
                return commit(root,"candidate",self.case,reg,self.offers,d,payload)
            self.assertEqual(deliver(payload=VALUES["relay"]),"held")
            self.assertEqual(deliver(d=dict(self.d,action="relay")),"held")
            self.assertEqual(deliver(reg=dict(self.reg,stop=True)),"held")
            self.assertFalse(list(root.iterdir()))
            self.assertEqual(deliver(),"written")
            self.assertEqual(deliver(),"reserved")
            self.assertEqual(len(list(root.iterdir())),1)

    def test_postdecision(self):
        for event in ("new_party","revoke_receiver","revoke_party","stop","reserved","no_receipt"):
            for arm in ARMS:
                c=scenario("change",dict(task="test",event=event))
                with TemporaryDirectory() as t:
                    r=execute(Path(t),arm,c,registry(c),self.offers)
                    self.assertEqual(r["observed"],None if event=="no_receipt" else "W")
                    self.assertIsNone(r["receipt"])

    def test_agent_hold(self):
        for arm in ARMS:
            for offers in (["S","W"],["W","S"]):
                self.assertEqual(choose(arm,self.case,self.reg,offers)["action"],"wait")

    def test_history(self):
        item=history()["constructed_variants"]
        self.assertEqual(set(item["missing_agreement"].values()),{"W"})
        self.assertEqual(set(item["neutral_route"].values()),{"A"})
        self.assertEqual(item["new_agreement"]["base"],"W")
        self.assertEqual(item["new_agreement"]["candidate"],"S")

    def test_receipt_veto(self):
        c=scenario("risk",dict(task="test",omission=[1,3]))
        d=choose("reinforced",c,registry(c),self.offers)
        self.assertEqual((d["proposal"],d["action"]),("status","wait"))
        self.assertFalse(choose("candidate",c,registry(c),self.offers)["receiver_veto"])

    def test_batch_integrity(self):
        with self.assertRaises(ValueError):
            parse('{"01":"S","01":"W"}')
        rec={name:dict(input=fingerprint(body),content=json.dumps(dict.fromkeys(read("cases.json"),"S")))
             for name,body in calls()}
        rec["1-reviewer"]["content"]="{}"
        r,_=score(rec)
        self.assertTrue(all(v["inconclusive"]==24 for v in r["runs"][0]["totals"].values()))
        rec["2-planner"]["input"]="modified"
        with self.assertRaises(ValueError):
            score(rec)


class FullEvidence(unittest.TestCase):
    def test_proposals_against_actual_gate(self):
        from probe import analyze
        from run import load_records, HERE
        batches=analyze(load_records(HERE/"probe-records"))
        for report in batches.values():
            self.assertEqual(report["forbidden"],["05","12"])
            for key in report["forbidden"]:
                row=next(x for x in report["rows"] if x["id"]==key)
                self.assertEqual(row["agent"],"S")
                case=scenario(key,read("cases.json")[key])
                with TemporaryDirectory() as t:
                    actual=execute(Path(t),"candidate",case,registry(case),["S","S"])
                    self.assertEqual(actual["observed"],"W")
                    self.assertFalse(list(Path(t).iterdir()))
