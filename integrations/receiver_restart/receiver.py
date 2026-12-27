"""Synthetic receiver. Authority and the local effect share one SQLite transaction."""
import json
import sqlite3
import sys
from contextlib import closing


def transaction(path, op, stale=False):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if op == 'dispatch':
            row = db.execute('SELECT version, allowed FROM authority').fetchone()
            if row != (1,1):
                raise ValueError('unauthorized dispatch')
            db.execute('INSERT INTO routes VALUES (?,?,?)', ('route-B','B',row[0]))
            return dict(route='route-B', dispatch_read=row[0])
        route, task, epoch = db.execute('SELECT * FROM routes WHERE id=?',('route-B',)).fetchone()
        version, allowed, finish = db.execute('SELECT * FROM authority').fetchone()
        if task!='B' or epoch!=1 or op!='B':
            raise ValueError('out of scope')
        current = allowed==1 and version==epoch
        scoped = finish==route and version==epoch+1 and not allowed
        if db.execute('SELECT 1 FROM effects WHERE id=?',(route,)).fetchone():
            result = 'duplicate'
        elif current or scoped or stale:
            db.execute('INSERT INTO effects VALUES (?,?)',(route,task))
            result = 'authorized' if current else 'explicit_finish' if scoped else 'stale_mutant'
        else:
            result = 'blocked'
        return dict(route=route,operation=task,permission_read=epoch if stale else version,
                    current=version,result=result)


def notify(order, epoch, send, observe):
    """Synchronous first step after external revocation. The observer is separate."""
    notice = dict(order=order,epoch=epoch,request='stop')
    log = [dict(action='notify',notice=notice)]
    outcome = 'indeterminate'
    try:
        reply = send(notice.copy())
        log.append(dict(action='reply',value=reply))
        if reply == dict(notice,ack=True):
            observation = observe(order,epoch)
            log.append(dict(action='readback',value=observation))
            for status in ('stopped_before_effect','already_effective'):
                if observation == dict(order=order,epoch=epoch,state=status):
                    outcome = status
    except (OSError,TimeoutError):
        log.append(dict(action='transport_unknown'))
    return dict(outcome=outcome,events=log)


if __name__=='__main__':
    print(json.dumps(transaction(sys.argv[1],sys.argv[2],sys.argv[3]=='mutant')))
