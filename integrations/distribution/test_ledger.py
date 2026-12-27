"""Separate from the scored study. The ledger lives in a temporary on-disk test folder."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from policy import scenario, registry, choose
from ledger import spend,enroll


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"sim.sqlite"
        enroll(self.path,{"subject":1,"backup":0})

    def make(self,identifier="one",**settings):
        c=scenario(identifier,dict(task="slot",**settings))
        r=registry(c)
        offers=["S","S"]
        return (self.path,c,r,offers,choose("candidate",c,r,offers))

    def state(self):
        with closing(sqlite3.connect(self.path)) as db:
            return (dict(db.execute("SELECT person,used FROM quota")),
                    db.execute("SELECT count(*) FROM effects").fetchone()[0])

    def test_competing(self):
        barrier=Barrier(2)
        def run(payload):
            barrier.wait(timeout=5)
            return spend(*payload)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(run,[self.make("a"),self.make("b")]))
        self.assertEqual(sorted(results),["new_review","status"])
        self.assertEqual(self.state(),({"subject":1,"backup":0},1))

    def test_restart_and_replay(self):
        self.assertEqual(spend(*self.make()),"status")
        self.assertEqual(spend(*self.make()),"reserved")
        self.assertEqual(spend(*self.make("next",quota=3,prior=1)),"new_review")
        self.assertEqual(spend(*self.make("next",quota=3,prior=1,relay="on_time")),"relay")
        self.assertEqual(self.state(),({"subject":1,"backup":0},2))
        with self.assertRaises(FileExistsError):
            enroll(self.path,{"subject":3})

    def test_no_partial_charge(self):
        self.assertEqual(spend(*self.make(second=True)),"new_review")
        self.assertEqual(self.state(),({"subject":0,"backup":0},0))

    def test_revocation(self):
        payload=self.make()
        payload[2]["agreements"]["subject"]["valid"]=False
        self.assertEqual(spend(*payload),"held")
        self.assertEqual(self.state(),({"subject":0,"backup":0},0))

    def test_rollback(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TRIGGER refuse BEFORE INSERT ON effects BEGIN SELECT RAISE(ABORT,'test'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            spend(*self.make())
        self.assertEqual(self.state(),({"subject":0,"backup":0},0))
