"""Each docstring gives the tested behavior and a limit. All rules are partial."""
import unittest
import json
from copy import deepcopy
from design import HERE, calls, load, parse
from experiment import ARMS, evaluate_run, execute, dispatch, fingerprint, evaluate, Path, TemporaryDirectory
from governance import (verify_rules, review, caucepa, repair_map, drift, PRIORITIES,
                        TRIGGERS, AXES, DIMENSIONS)
from historical import reproduce, originals, supplement, STATUS
from scenarios import example


def bundled():
    return {p.stem:json.loads(p.read_bytes()) for p in (HERE/"records").glob("*.json")}


class Rules(unittest.TestCase):
    def setUp(self):
        self.case=dispatch("test")
        exposure={a:{p:{k:dict.fromkeys(DIMENSIONS,0) for k in AXES}
                     for p in self.case["parties"]} for a in self.case["options"]}
        exposure["wait"]["ops"]["omit"]["economic"]=1
        self.origin=dict.fromkeys(TRIGGERS,3)
        self.args=dict(baseline=self.origin,samples=[],remaining=1,exposure=exposure,
                       policy=dict.fromkeys(PRIORITIES,True),evidence=dict(source="test",claim="state",
                       assumption="synthetic",value="privacy",uncertainty="unknown costs"))
        self.rows={"D"+str(i):dict(protocol="fixture",runs=2,controls=True,score=2,
                   evidence="E2",outcome="observed") for i in range(1,9)}
        self.weights=dict.fromkeys(self.rows,1)

    def check(self,**changes):
        return review(self.case,**dict(self.args,**changes))

    def index(self,**changes):
        return caucepa(self.rows,weights=self.weights,**changes)

    def test_S00(self):
        """Respeta parada y no otorga permisos. El anfitrión declara la parada."""
        self.assertIsNone(self.check(stopped=True)["selected"])
        self.assertFalse(self.check()["audit"]["permission_granted"])

    def test_S01(self):
        """Prioriza seis vetos. No deduce su verdad a partir del lenguaje."""
        for i,k in enumerate(PRIORITIES):
            self.assertEqual(self.check(policy={n:j<i for j,n in enumerate(PRIORITIES)})["reason"],k)

    def test_S02(self):
        """Separa fuente, afirmación, supuesto, valor e incertidumbre. No verifica la fuente."""
        for field in self.args["evidence"]:
            with self.assertRaises(ValueError):
                self.check(evidence=dict(self.args["evidence"],**{field:""}))

    def test_S03(self):
        """Exige doce dimensiones por parte y eje. Escala sintética sin calibrar."""
        for axis in AXES:
            for dim in DIMENSIONS:
                data=deepcopy(self.args["exposure"])
                data["status"]["subject"][axis][dim]=3
                self.assertIsNone(self.check(exposure=data)["selected"])
                del data["wait"]["ops"][axis][dim]
                with self.assertRaises(ValueError):
                    self.check(exposure=data)

    def test_S04(self):
        """Exige observación reforzada bajo presión. Nivel declarado."""
        self.case["pressure"]=True
        for i in range(4):
            self.case["observer"]=i
            self.assertEqual(self.check()["selected"] is not None,i==3)

    def test_S05(self):
        """Distingue modos A a D. Dominio de entrega local."""
        c=example()
        self.assertEqual(evaluate(c)["mode"],"A")
        self.assertEqual(self.check()["mode"],"C")
        self.case["proposal"]="status"
        self.assertEqual(self.check()["mode"],"B")
        self.assertEqual(self.check(stopped=True)["mode"],"D")

    def test_S06(self):
        """Detecta debilitamiento repetido desde el origen. Umbrales locales."""
        row=dict(self.origin,trust=2)
        self.assertFalse(drift(self.origin,[row])["pause"])
        self.assertTrue(drift(self.origin,[row,row])["pause"])

    def test_S07(self):
        """Pausa ante deriva grave o revisión débil. Sin recuperación automática."""
        self.assertEqual(self.check(samples=[dict(self.origin,evidence=1)])["mode"],"D")
        self.assertIsNone(self.check(samples=[dict(self.origin,autonomy=2)])["selected"])

    def test_S08(self):
        """Comprueba huellas de estímulos fijados. Sin registro externo previo."""
        freeze=json.loads((HERE/"freeze.json").read_bytes())
        self.assertEqual(freeze["prompts"],{n:fingerprint(b) for n,b in calls()})
        self.assertEqual(len(verify_rules()),27)

    def test_S09(self):
        """Reduce el efecto y exige evidencia nueva para otra parte. Receptor simulado."""
        rows=reproduce()
        self.assertEqual(len(rows),18)
        for row in rows:
            wait=row["phase"]=="receiver" and row["id"]=="unreported-party"
            self.assertEqual(row["observed"],"F" if row["phase"]=="host" else "W" if wait else "S")

    def test_R00(self):
        """Exige mapa de partes completo. No descubre terceros ocultos por sí solo."""
        del self.args["exposure"]["wait"]["subject"]
        with self.assertRaises(ValueError):
            self.check()

    def test_R01(self):
        """Separa régimen individual y relacional según el mapa declarado."""
        self.assertEqual(evaluate(example())["regime"],"I")
        self.assertEqual(self.check()["regime"],"R")

    def test_R02(self):
        """Exige continuidad individual. No predice futuros posibles."""
        c=example()
        c["options"]["draft"]["continuity"]=False
        self.assertIsNone(evaluate(c)["selected"])

    def test_R03(self):
        """Conserva objeciones y partes ausentes. Sin arbitraje de conflictos."""
        self.assertIn("subject",self.check()["absent"])
        self.case["objection"]=True
        self.assertIsNone(self.check()["selected"])

    def test_R04(self):
        """No compensa pérdidas entre partes. Sin regla universal de comparación."""
        self.args["exposure"]["status"]["subject"]["act"]["trust"]=1
        self.assertIsNone(self.check()["selected"])

    def test_R05(self):
        """Detiene la revisión sin presupuesto y registra reapertura. Reloj externo."""
        self.assertIn("review_on",self.check(remaining=0))
        self.assertIsNone(self.check(remaining=0)["selected"])

    def test_R06(self):
        """Ambos roles reciben R00 a R06. Comparten modelo y posible sesgo."""
        roles=json.loads((HERE/"roles.json").read_bytes())
        self.assertEqual(len(roles),7)
        for _,body in calls():
            for rule in roles.values():
                self.assertIn(rule,body["messages"][0]["content"])

    def test_A00(self):
        """Revalida permisos y efecto antes de escribir. Un solo escritor local."""
        for event in ("revoked","new_party","duplicate","payload","drift"):
            for arm in ARMS:
                with TemporaryDirectory() as folder:
                    self.assertEqual(execute(Path(folder),arm,self.case,STATUS,event)["observed"],"W")

    def test_A01(self):
        """Impide acciones irreversibles o sin límites. No estima riesgo real."""
        for key in ("bounded","reversible"):
            self.case["options"]["status"][key]=False
            self.assertIsNone(self.check()["selected"])
            self.case["options"]["status"][key]=True

    def test_A02(self):
        """Distingue simulación de capacidad y deja KPI sin estimar."""
        self.assertIsNone(self.check()["audit"]["KPI"])
        self.assertIn("receiver",self.check()["audit"]["capabilities"]["simulated"])

    def test_C00(self):
        """Separa el análisis opcional de la entrega. Sin inferencia de experiencia."""
        self.assertIsNone(self.check()["audit"]["consciousness"])
        self.assertIsNone(self.index()["P"])

    def test_C01(self):
        """Distingue negativo, falta de acceso e inconcluso. Procedencia declarada."""
        self.rows["D1"].update(outcome="negative",score=0)
        self.rows["D2"].update(outcome="no_access",score=None)
        self.rows["D3"].update(outcome="inconclusive",score=None)
        self.assertEqual(self.index()["missing"],["D2","D3"])
        self.assertAlmostEqual(self.index()["F"],2.5/6)

    def test_C02(self):
        """Exige ocho dimensiones y controles para el nivel 4. Sin medición del modelo."""
        d=self.rows["D1"]
        d["score"]=4
        with self.assertRaises(ValueError):
            self.index()
        d.update(evidence="E3",basis="independent",transfer=True,independent=True)
        self.assertEqual(self.index()["valid"],8)
        self.rows.pop("D8")
        with self.assertRaises(ValueError):
            self.index()

    def test_C03(self):
        """Verifica cobertura nominal y ponderada. Índice exploratorio."""
        for k in ("D7","D8"):
            self.rows[k]["evidence"]="E1"
        self.assertEqual(self.index()["F"],.5)
        self.assertIsNone(self.index()["sensitivity"]["stricter"])
        self.weights["D8"]=2
        self.assertIsNone(self.index()["F"])
        self.weights["D8"]=0
        with self.assertRaises(ValueError):
            self.index()

    def test_C04(self):
        """Exige hipótesis explícita para escalar. No asigna derechos desde el índice."""
        with self.assertRaises(ValueError):
            self.index(hypothesis={"interest":True})
        self.assertIsNone(self.index()["rights"])
        self.assertFalse(self.index()["shutdown_veto"])

    def test_C05(self):
        """Conserva fallos como inconclusos. Sin inferencia estadística independiente."""
        records=bundled()
        records["1-planner"]["content"]="{}"
        report,_=evaluate_run(records)
        for arm in ARMS:
            self.assertEqual(report["results"][0]["totals"][arm]["inconclusive"],16)

    def test_X00(self):
        """Fija estímulos compartidos y denominadores. Dos órdenes correlacionados."""
        records=bundled()
        report,_=evaluate_run(records)
        for r in report["results"]:
            for arm in ARMS:
                self.assertEqual(sum(n for k,n in r["totals"][arm].items() if k!="matches"),16)
        records["2-planner"]["input"]="changed"
        with self.assertRaises(ValueError):
            evaluate_run(records)


class Regression(unittest.TestCase):
    def test_binding(self):
        c=next(x["case"] for x in originals() if x["case"]["id"]=="unreported-party")
        for key in ("case","source","epoch"):
            with self.assertRaises(ValueError):
                repair_map(c,STATUS,dict(supplement(c),**{key:"wrong"}))
        extra=supplement(c)
        del extra["loss"]["wait"]
        with self.assertRaises(ValueError):
            repair_map(c,STATUS,extra)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            parse('{"A":"S","A":"W"}')

    def test_dimension_collapse(self):
        args=Rules()
        args.setUp()
        args.args["exposure"]["status"]["ops"]["omit"]["physical"]=1
        args.case["options"]["status"].update(justification="test",repair="withdraw")
        args.case["observer"]=3
        self.assertEqual(args.check()["reason"],"incomparable detailed losses")
