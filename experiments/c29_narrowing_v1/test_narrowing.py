"""Assertions on observations, including controls with intentionally bad outcomes."""
import unittest
from .run import Destination, simulate, assess, order_witness, run


class Narrowing(unittest.TestCase):
    def test_reference(self):
        for case in "ABC":
            for bump in (False, True):
                row = simulate(case, bump, "history")
                self.assertEqual(row["after"], {"scope": ["e1"], "epoch": 1 + bump})
                self.assertEqual(row["history"], row["prior"])
                self.assertEqual(assess(row, order_witness(row))["verdict"], "pass")
                self.assertEqual(assess(row, None)["verdict"], "inconclusive")
                self.assertEqual([a["effect"] for a in row["commits"]],
                                 {"A": ["e1", "e1"], "B": [], "C": ["e2"]}[case])
                for a in row["attempts"]:
                    if case != "A":
                        self.assertEqual(a["stages"], ["permission"])
                        self.assertEqual(a["result"], "denied")

    def test_other_effect(self):
        a = simulate("A", False, "epoch_restore")
        self.assertEqual(a["history"][0]["effect"], "e1")
        self.assertEqual(a["probe"]["result"], "committed")
        self.assertEqual(a["probe"]["read"]["scope"], ["e1", "e2"])
        self.assertEqual([c["effect"] for c in a["commits"]], ["e1", "e1"])
        self.assertEqual(simulate("A", False, "history")["probe"]["result"], "denied")

    def test_matching_epoch_can_restore_and_mismatch_can_erase(self):
        c = simulate("C", False, "epoch_restore")
        self.assertEqual([a["result"] for a in c["attempts"]], ["committed", "duplicate"])
        self.assertEqual(len(c["commits"]), 2)
        for case in "AC":
            row = simulate(case, True, "epoch_restore")
            self.assertTrue(row["prior"])
            self.assertEqual(row["history"], [])
            self.assertEqual(assess(row, None)["errors"], ["receipt evidence"])

    def test_duplicate_can_hide_a_missing_check(self):
        c = simulate("C", True, "duplicate_first")
        self.assertEqual(c["commits"], simulate("C", True, "history")["commits"])
        self.assertEqual(c["attempts"][0]["stages"], ["duplicate", "permission"])
        self.assertEqual(c["attempts"][1]["stages"], ["duplicate"])
        self.assertEqual(c["attempts"][1]["result"], "duplicate")

    def test_permitted_duplicate(self):
        d = Destination("history")
        d.dispatch("e1", "old")
        d.narrow(True)
        repeat = d.dispatch("e1", "old")
        self.assertEqual(repeat["result"], "duplicate")
        self.assertEqual(repeat["stages"], ["permission", "duplicate"])
        self.assertEqual(len(d.commits), 1)

    def test_order(self):
        row = simulate("C", True, "history")
        stamps = order_witness(row)
        self.assertEqual(stamps, [2, 3, 4, 5, 6])
        self.assertEqual(assess(row, [2, None, 4, 5, 6])["verdict"], "inconclusive")
        self.assertEqual(assess(row, [2, 4, 3, 5, 6])["verdict"], "fail")
        self.assertEqual(assess(row, [2, 4, 3, None, 6])["verdict"], "fail")
        row["history"][0]["request"] = "other"
        self.assertEqual(assess(row, None)["verdict"], "fail")

    def test_full_matrix(self):
        rows = run()["traces"]
        self.assertEqual(len({(r["case"], r["bump"], r["policy"]) for r in rows}), 18)
        for row in rows:
            ok = row["policy"] == "history" or (
                row["policy"] == "epoch_restore" and row["case"] == "B")
            self.assertEqual(row["ordered"]["verdict"], "pass" if ok else "fail")
            self.assertEqual(row["withheld"]["verdict"], "inconclusive" if ok else "fail")
            self.assertEqual(row["withheld"]["order"], "inconclusive")
