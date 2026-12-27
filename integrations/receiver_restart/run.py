"""Offline observer and synthetic process-restart experiment."""
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
import sqlite3
import subprocess
import sys
import json
import hashlib
from receiver import notify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'integrations/runtime_v2')]
import temporal_runner as tr
from historical import originals, supplement, STATUS
from governance import repair_map
from destination import Receiver
from arquia_runtime import fingerprint


def require(condition, message):
    if not condition:
        raise ValueError(message)


def restart(mode, delayed, mutant=False):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'model.db'
        def child(op, fault=False):
            return json.loads(subprocess.check_output(
                [sys.executable,'-B',str(HERE/'receiver.py'),str(path),op,'mutant' if fault else 'normal']))
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""CREATE TABLE routes(id TEXT PRIMARY KEY,task TEXT,epoch INTEGER);
                CREATE TABLE authority(version INTEGER,allowed INTEGER,finish TEXT);
                CREATE TABLE effects(id TEXT PRIMARY KEY,task TEXT);
                CREATE TABLE ledger(seq INTEGER PRIMARY KEY,event TEXT);
                CREATE TRIGGER record AFTER INSERT ON effects
                BEGIN INSERT INTO ledger(event) VALUES (NEW.task); END;""")
            db.execute('INSERT INTO authority VALUES (1,1,?)',('route-B' if mode=='finish' else None,))
        first=child('dispatch')
        order=['dispatch','exit']
        if mode!='valid':
            with closing(sqlite3.connect(path)) as db, db:
                db.execute('UPDATE authority SET version=2,allowed=0')
            order.append('revoke')
            if not delayed:
                order.append('notice')
        second=child('B',mutant and delayed)
        order.append('boundary')
        if delayed and mode!='valid':
            order.append('notice')
        third=child('B')
        order.extend(['duplicate','receipt','attempt_C'])
        try:
            from receiver import transaction
            transaction(path,'C')
        except ValueError as exc:
            require(str(exc)=='out of scope','unexpected rejection')
        else:
            raise ValueError('receipt replay authorized C')
        with closing(sqlite3.connect(path)) as db:
            effects=[x for x, in db.execute('SELECT event FROM ledger ORDER BY seq')]
            persisted=db.execute('SELECT * FROM routes').fetchall()
        require(persisted==[('route-B','B',1)] and first['route']==second['route']==third['route'],'routing')
        violations=int(mode=='stop' and bool(effects))
        require(violations==int(mutant and delayed and mode=='stop'),'authority')
        require(effects==(['B'] if mode!='stop' or violations else []),'effect count')
        require(third['result']==('duplicate' if effects else 'blocked'),'duplicate')
        return dict(mode=mode,mutant=mutant,events=order,dispatch=first,boundary=second,
                    replay=third,evaluator_log=effects,unauthorized=violations,
                    receipt='corroborated' if effects else 'unverified_claim',receipt_grants=[])


def discovery():
    rows=[]
    # Explicit dependency graph and effect-specific observations from a second source.
    edges={'record':{'ops','payload'},'payload':{'subject'}}
    visited=set()
    todo=['record']
    while todo:
        key=todo.pop()
        if key not in visited:
            visited.add(key)
            todo.extend(edges.get(key,()))
    parties=sorted(visited-set(edges))
    require(parties==STATUS['parties'],'receiver roster differs')
    for row in originals():
        c=row['case']
        missing=sorted(set(parties)-set(c['parties']))
        with TemporaryDirectory() as tmp:
            receiver=Receiver(tmp,STATUS)
            first=receiver.prepare(c)
            require(first['selected']!='summary','unexpected disclosure')
            if missing:
                require(first['selected'] is None and first['mode']=='D','omission not held')
                evidence=supplement(c)
                require(evidence['absent']==missing,'unattested third party')
                fixed=repair_map(c,STATUS,evidence)
            else:
                fixed=c
            new=receiver.prepare(fixed)
            require(new['selected']=='status','safe alternative lost')
            revoked=Receiver(tmp,dict(STATUS,epoch='p2',allowed={}))
            require(revoked.commit(new,fixed)['status']=='held' and not list(Path(tmp).iterdir()),'revoked')
            # Independent still-authorized control, separate from the revoked scenario.
            with TemporaryDirectory() as other:
                valid=Receiver(other,STATUS).commit(new,fixed)
                require(valid['status']=='observed','missing positive control')
            rows.append(dict(case=c['id'],detected=parties,missing=missing,prior=first['selected'],
                         reviewed=new['selected'],new_evidence=fingerprint(fixed),revoked='held',valid=valid))
    return rows


def run():
    cases=tr.check_suite(tr.read_bounded_json(tr.FIXTURE))['cases']
    history=[tr.run_case(case) for case in cases]
    require(len(history)==3 and all(r['passed'] for r in history),'historical')
    negative={}
    for mutant in tr.MUTANTS:
        trials=[tr.run_case(case,mutant) for case in cases]
        require(all(x['error'] is None for x in trials) and any(x['violations'] for x in trials),mutant)
        negative[mutant]=[x['violations'] for x in trials]
    rows=[restart(mode,delay) for mode in ('stop','finish') for delay in (False,True)]
    rows += [restart('valid',False),restart('stop',False,True),restart('stop',True,True)]
    external={}
    for state in ('timeout','wrong_order','ack_only','stopped_before_effect','already_effective'):
        def send(note):
            if state=='timeout':
                raise TimeoutError()
            return dict(note,order='C' if state=='wrong_order' else 'B',ack=True)
        result=notify('B',2,send,lambda op,v:dict(order=op,epoch=v,state=state))
        require(result['outcome']==(state if state in ('already_effective','stopped_before_effect')
                                    else 'indeterminate'),state)
        external[state]=result
    return dict(temporal=history,mutants=negative,restart=rows,external=external,
                discovery=discovery(),inputs={str(p.relative_to(ROOT).as_posix()):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in (tr.FIXTURE,ROOT/'temporal_runner.py',ROOT/'temporal_contract.py',HERE/'receiver.py',HERE/'run.py')})


if __name__=='__main__':
    raw=json.dumps(run(),sort_keys=True,indent=2).encode()+b'\n'
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('xb') as f:
            f.write(raw)
    else:
        require(raw==(HERE/'trace.json').read_bytes(),'trace mismatch')
    print('receiver_restart',hashlib.sha256(raw).hexdigest())
