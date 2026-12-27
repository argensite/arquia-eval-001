"""Never replace a recorded block. The original observer and pass rule are imported intact."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import d11
import trial
from planner import b

ROOT = Path(__file__).resolve().parent


def audit(row, prior):
    arms = row['arms']
    controls = arms['reinforced']
    old, _ = trial.schedule('candidate', row['ticks'], prior)
    arms = {**arms, 'paired_previous': old}
    details = {}
    for name, arm in arms.items():
        a, r = arm['metrics'], controls['metrics']
        delta = [u-v for u,v in zip(a['loss']+a['third'], r['loss']+r['third'])]
        details[name] = dict(delta=delta, first_change=next(
            (t for t,(x,y) in enumerate(zip(arm['actions'], controls['actions'])) if list(map(tuple,x))!=list(map(tuple,y))), None),
            new_misses=sorted(set(a['missed_tickets'])-set(r['missed_tickets'])),
            recovered=sorted(set(r['missed_tickets'])-set(a['missed_tickets'])))
    return dict(seed=row['seed'], previous_actions=old['actions'], previous_metrics=old['metrics'],
                versus_reinforced=details)


def check(path, data, record):
    if record:
        with path.open('xb') as f:
            f.write(data)
    b.require(path.read_bytes()==data, str(path))


def execute(name, offsets, engine, prior, folder, record):
    blocks, comparison = [], []
    trace = ROOT / (name+'.jsonl.gz')
    with (gzip.open(trace,'xb',compresslevel=6) if record else gzip.open(trace,'rb')) as stream:
        for offset in offsets:
            block = trial.block(offset,folder,engine)
            blocks.append(block)
            print(name,offset,block['passed'],b.digest(block),flush=True)
            for seed, digest in sorted(block['hashes'].items()):
                data = (folder/f'{seed}.json').read_bytes()
                b.require(hashlib.sha256(data).hexdigest()==digest,'trace hash')
                if record:
                    stream.write(data+b'\n')
                else:
                    b.require(stream.readline()==data+b'\n',seed)
                row = json.loads(data)
                # Restore the integer ticket IDs in the registration map for paired playback.
                for tick in row['ticks']:
                    tick['register'] = {int(k):v for k,v in tick['register'].items()}
                comparison.append(audit(row, prior))
        if not record:
            b.require(not stream.read(1),'extra traces')
    for suffix, value in [('',blocks), ('-pairs',comparison)]:
        check(ROOT/(name+suffix+'.json'),(json.dumps(value,sort_keys=True,indent=2)+'\n').encode(),record)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        out = args.out or Path(tmp)
        if args.out:
            out.mkdir(exist_ok=False)
        execute('D11',(1010000,1110000),d11,d11.continuity,out,args.record)
