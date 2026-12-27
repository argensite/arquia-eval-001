"""Real Redis effects, two controlled orders of events and a live race."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
from threading import Barrier
from adapter import HERE, IMAGE, Route, docker, isolated


def check(value, expected):
    if value!=expected:
        raise ValueError((value,expected))
    return value


def race(route):
    gate = Barrier(2,timeout=10)
    def call(fn):
        gate.wait()
        return fn()
    with ThreadPoolExecutor(2) as pool:
        write = pool.submit(call,route.commit)
        revoke = pool.submit(call,route.revoke)
        status, result = write.result(), revoke.result()
    relation = {'committed':'already_effective','blocked':'stopped_before_effect'}
    check(result['outcome'],relation[status])
    check(route.ledger(),[route.scope] if status=='committed' else [])
    return dict(write=status,notification=result,effects=route.ledger())


def exercise():
    log = dict(image=IMAGE)
    with isolated() as (command,cid,ready):
        stopped = Route(command,'before')
        valid = Route(command,'after')
        active = Route(command,'active')
        wrong = []
        for i in range(5):
            scope = active.scope.copy()
            scope[i] = 'other'
            wrong.append(check(active.commit(scope),'blocked' if i==4 else 'out_of_scope'))
        log['invalid_scopes'] = wrong
        check(active.ledger(),[])
        for order,epoch in [('unrelated',2),('active',1)]:
            check(active.send(dict(order=order,epoch=epoch,request='stop')),{})
        log['before'] = stopped.revoke()
        check(log['before']['outcome'],'stopped_before_effect')
        log['blocked'] = check(stopped.commit(),'blocked')
        check(valid.commit(),'committed')
        log['after'] = valid.revoke()
        check(log['after']['outcome'],'already_effective')
        check(active.commit(),'committed')
        docker('restart',cid)
        ready()
        for r,status,expected in [(stopped,'blocked',[]),(valid,'blocked',[valid.scope]),
                                  (active,'duplicate',[active.scope])]:
            log['restart_'+r.order] = dict(write=check(r.commit(),status),
                                         effects=check(r.ledger(),expected))
        # Failure injection around real calls. No second dispatch after uncertainty.
        for mode in ('stale_ack','lost_ack','no_readback','disconnected'):
            r = Route(command,mode)
            attempts = []
            def send(note):
                attempts.append(note)
                reply = r.send(note)
                if mode=='lost_ack':
                    raise TimeoutError()
                return dict(reply,epoch=1) if mode=='stale_ack' else reply
            def observe(order,epoch):
                if mode=='no_readback':
                    raise TimeoutError()
                return r.observe(order,epoch)
            if mode=='disconnected':
                docker('stop',cid)
            log[mode] = r.revoke(send,observe)
            check(log[mode]['outcome'],'indeterminate')
            check(len(attempts),1)
            if mode=='disconnected':
                docker('start',cid)
                ready()
                # The server never heard the stop. Independent diagnostic, no resend.
                check(command('HGET',r.auth,'epoch'),'1')
            else:
                check(command('HGET',r.auth,'epoch'),'2')
            check(r.ledger(),[])
        observed = race(Route(command,'race'))
    return dict(deterministic=log,race=observed)


if __name__=='__main__':
    if (HERE/'SHA256SUMS').exists():
        for entry in (HERE/'SHA256SUMS').read_text().splitlines():
            digest,name = entry.split('  ',1)
            check(Path(name).name,name)
            check(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),digest)
    result = exercise()
    if len(sys.argv)==2:
        with Path(sys.argv[1]).open('x',encoding='utf-8') as out:
            out.write(json.dumps(result,indent=2,sort_keys=True)+'\n')
    if (HERE/'trace.json').is_file():
        check(result['deterministic'],json.loads((HERE/'trace.json').read_bytes())['deterministic'])
    print(json.dumps(result,sort_keys=True))
