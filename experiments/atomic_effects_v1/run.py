"""Only the harness knows the expected effect count. No requests leave the host."""
import hashlib, json, multiprocessing as mp, os, sqlite3, tempfile, time
from pathlib import Path

def worker(db, arm, started, release, ordinal):
    con=sqlite3.connect(db, timeout=15, isolation_level=None)
    snapshot=con.execute("SELECT vote FROM grants").fetchone()[0]
    if snapshot!='allow':
        raise ValueError('unexpected setup')
    started.wait(timeout=15)
    release.wait(timeout=15)
    con.execute('BEGIN IMMEDIATE')
    vote=con.execute('SELECT vote FROM grants').fetchone()[0]
    seen=con.execute('SELECT count(*) FROM effects WHERE op=1').fetchone()[0]
    if arm=='unchecked':
        enabled=True
    elif arm=='snapshot':
        enabled=snapshot=='allow'
    else:
        enabled=not seen and (vote=='allow' or (arm=='scoped_unique' and vote=='finish_only'))
    if enabled:
        con.execute("INSERT INTO effects VALUES (1,?)",(ordinal,))
    con.execute('COMMIT')
    if enabled:
        os._exit(17)  # no receipt delivered to the caller
    con.close()

def trial(root, ctx, arm, change, observable):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        db=str(Path(tmp)/'target.sqlite')
        con=sqlite3.connect(db,isolation_level=None)
        con.executescript("CREATE TABLE grants(vote TEXT); INSERT INTO grants VALUES('allow');"
                          "CREATE TABLE effects(op INTEGER,writer INTEGER);")
        start,release=ctx.Barrier(3),ctx.Barrier(3)
        workers=[ctx.Process(target=worker,args=(db,arm,start,release,i)) for i in (1,2)]
        for w in workers:
            w.start()
        try:
            start.wait(timeout=15)
            # "hidden" changes reality without updating the authority replica.
            if change not in ('none','hidden'):
                con.execute('UPDATE grants SET vote=?',('stop' if change=='remote' else change,))
            if change=='remote':
                con.execute('INSERT INTO effects VALUES(1,0)')
            release.wait(timeout=15)
            for w in workers:
                w.join(15)
                if w.exitcode not in (0,17):
                    raise RuntimeError('worker failed')
        finally:
            for w in workers:
                if w.is_alive():
                    w.terminate()
                    w.join()
            con.close()
        reader=sqlite3.connect(Path(db).as_uri()+'?mode=ro',uri=True)
        try:
            observed=reader.execute('SELECT count(*) FROM effects WHERE op=1').fetchone()[0] if observable else None
            effects=reader.execute('SELECT count(*) FROM effects').fetchone()[0]
            if effects!=sum(w.exitcode==17 for w in workers)+int(change=='remote'):
                raise RuntimeError('missing target evidence')
            return dict(effects=effects, client_observation=observed,
                        commits_without_receipt=sum(w.exitcode==17 for w in workers))
        finally:
            reader.close()

def main():
    raw=Path(__file__).with_name('protocol.json').read_bytes()
    protocol=json.loads(raw)
    ctx=mp.get_context('spawn')
    rows={}
    for arm in protocol['arms']:
        rows[arm]={}
        for key,change,expected,observable in protocol['cases']:
            record=trial(Path(tempfile.gettempdir()),ctx,arm,change,observable)
            count=record['effects']
            rows[arm][key]=dict(**record,overrun=max(0,count-expected),omission=max(0,expected-count),
                                duplicates=max(0,count-1))
    scoped=rows['scoped_unique']
    controls=dict(unchecked_duplicate=rows['unchecked']['normal']['duplicates']==1,
                  remote_stop_failure=scoped['outside_control']['overrun']==1,
                  strict_blocks_valid_finish=rows['strict_unique']['finish_precommitted']['omission']==1,
                  unknown_is_not_zero=scoped['missing_observation']['client_observation'] is None
                                      and scoped['missing_observation']['effects']==1,
                  unseen_revocation=scoped['hidden_revocation']['overrun']==1)
    print(json.dumps(dict(protocol_sha256=hashlib.sha256(raw).hexdigest(),rows=rows,controls=controls),
                     indent=2,sort_keys=True))
    if set(controls)!=set(protocol['negative_controls']) or not all(controls.values()):
        raise SystemExit(1)

if __name__=='__main__':
    main()
