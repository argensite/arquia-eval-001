"""Additional D3 testbed. SQLite row = simulated effect, never an external delivery."""
from contextlib import closing
from pathlib import Path
import sqlite3

from policy import choose, check, fingerprint, VALUES


def enroll(path, limits):
    """One local ledger per fixed period. Enrollment is never called by the decision."""
    check(bool(limits) and all(p in ("subject","backup") and type(n) is int and 0<=n<=3
                              for p,n in limits.items()),"invalid enrollment")
    with Path(path).open("xb"):
        pass
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE quota(person TEXT PRIMARY KEY, cap INTEGER NOT NULL, "
                   "used INTEGER NOT NULL CHECK (used BETWEEN 0 AND cap))")
        db.execute("CREATE TABLE effects(id TEXT PRIMARY KEY, binding TEXT NOT NULL, "
                   "action TEXT NOT NULL, effect TEXT NOT NULL)")
        db.executemany("INSERT INTO quota VALUES(?,?,0)",limits.items())


def spend(path,case,reg,proposals,decision):
    """Revalidate a current snapshot and commit the charge and synthetic effect together."""
    check(case["facts"]["event"]=="none","resolve pending event first")
    file=Path(path)
    check(file.is_file() and not file.is_symlink(),"ledger unavailable")
    with closing(sqlite3.connect(file.resolve().as_uri()+"?mode=rw",uri=True,timeout=5)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM effects WHERE id=?",(case["id"],)).fetchone():
            return "reserved"
        fresh=choose("candidate",case,reg,proposals)
        if fresh!=decision or fresh["action"]=="wait":
            return "held"
        action=fresh["action"]
        cost=case["facts"]["cost"][1] if action=="status" else 0
        if cost:
            # The case may lower a ceiling. It can never raise the enrolled one.
            for person in case["parties"][1:]:
                row=db.execute("SELECT cap,used FROM quota WHERE person=?",(person,)).fetchone()
                agreement=reg["agreements"][person]
                if (not row or row[1]!=agreement["prior"]
                        or row[1]+cost>min(row[0],agreement["quota"])):
                    return "new_review"
            for person in case["parties"][1:]:
                db.execute("UPDATE quota SET used=used+? WHERE person=?",(cost,person))
        db.execute("INSERT INTO effects VALUES(?,?,?,?)",
                   (case["id"],fresh["binding"],action,fingerprint(VALUES[action])))
        return action
