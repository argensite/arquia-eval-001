"""Dedicated integration fixture. No connection to a pre-existing Redis service."""
import json
from contextlib import contextmanager
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'receiver_restart'))
from receiver import notify

IMAGE = 'redis@sha256:ff02b58f971e7d7d156a1267e283fcbbeee91773b6aa36c49dac28ecfe28eadf'
EFFECT = (HERE/'effect.lua').read_text()
STOP = (HERE/'stop.lua').read_text()


def docker(*args):
    try:
        return subprocess.check_output(['docker',*args],timeout=25,text=True,stderr=subprocess.PIPE).strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise OSError('Docker command failed or timed out') from exc


@contextmanager
def isolated():
    cid = docker('run','-d','--pull=never','--network=none','--memory=128m','--cpus=0.5',
                 IMAGE,'redis-server','--appendonly','yes','--appendfsync','always','--save','')
    if not re.fullmatch('[a-f0-9]{64}',cid):
        raise ValueError('invalid disposable container ID')

    def command(*args):
        raw = docker('exec',cid,'redis-cli','--json',*args)
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise OSError('unreadable receiver response') from exc

    def ready():
        for _ in range(40):
            try:
                if command('PING')=='PONG':
                    return
            except OSError:
                pass
            time.sleep(.1)
        raise OSError('server unavailable')

    try:
        ready()
        yield command, cid, ready
    finally:
        docker('rm','-f','-v',cid)


class Route:
    def __init__(self, command, order):
        self.command, self.order = command, order
        self.auth, self.effects = 'grant:'+order, 'effects:'+order
        self.scope = [order,'route-B','person-6','B','1']
        fields = zip(('order','route','person','task','epoch'),self.scope)
        if command('HSETNX',self.auth,'order',order)!=1:
            raise ValueError('order already exists')
        command('HSET',self.auth,*(x for pair in fields for x in pair))

    def commit(self,scope=None):
        return self.command('EVAL',EFFECT,'2',self.auth,self.effects,*(scope or self.scope))

    def send(self,note):
        reply = self.command('EVAL',STOP,'1',self.auth,note['order'],str(note['epoch']),note['request'])
        if reply==[self.order,'2','stop']:
            return dict(order=reply[0],epoch=int(reply[1]),request=reply[2],ack=True)
        return {}

    def ledger(self):
        return [json.loads(x) for x in self.command('LRANGE',self.effects,'0','-1')]

    def observe(self,order,epoch):
        current = self.command('HMGET',self.auth,'order','route','person','task','epoch')
        if (order,epoch)!=(self.order,2) or current!=[*self.scope[:4],'2']:
            return {}
        entries = self.ledger()
        if entries not in ([],[self.scope]):
            return {}
        state = 'already_effective' if entries else 'stopped_before_effect'
        return dict(order=order,epoch=epoch,state=state)

    def revoke(self,send=None,observe=None):
        return notify(self.order,2,send or self.send,observe or self.observe)
