"""Separate four-turn hindsight search. Never called by an online controller."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'integrations'/'causal_capacity'))
import planner
import trial
from planner import b


def find(row, start=12):
    ticks, base = row['ticks'], row['arms']['reinforced']
    target = base['metrics']
    original = [tuple(map(tuple,p)) for p in base['actions']]
    jobs = {j['id']:j for tick in ticks for j in tick['arrivals']}
    registry = {}
    for tick in ticks:
        tick['register'] = {int(k):v for k,v in tick['register'].items()}
        registry.update(tick['register'])
    caps = [min(v,target['worst']-1) for v in target['loss']]+target['third']
    old_promises = {k for k in target['missed_tickets'] if registry[k][2]}
    nodes = 0

    def search(t, queue, actions, workers, loads, losses, critical, count):
        nonlocal nodes
        nodes += 1
        if (max(loads)>target['peak_staff'] or critical>target['critical'] or
                any(l>c for l,c in zip(losses,caps)) or
                count+sum(z['slots'] for z in ticks[t:])<target['served']):
            return None
        if t==len(ticks):
            m = trial.observe(ticks,actions)
            b.require(b.advantage(m,target) and m['promised']<=target['promised']
                      and m['loss']+m['third']==losses, 'witness audit')
            return dict(actions=actions,metrics=m,first=next(
                        i for i,(x,y) in enumerate(zip(actions,original)) if x!=y))
        now = ticks[t]
        q = {**queue,**{j['id']:j for j in now['arrivals']}}
        options = planner.eligible(now,q,workers,t,registry)
        if t<start:
            b.require(original[t] in options, 'prefix infeasible')
            options = [original[t]]
        for plan in sorted(options,key=lambda p:(p!=original[t],-len(p),p)):
            picked = dict(plan)
            used = list(picked.values())
            lost = [k for k in q if k not in picked and jobs[k]['deadline']==t]
            if any(registry[k][2] and k not in old_promises for k in lost):
                continue
            harm = losses.copy()
            for k in lost:
                for i in registry[k][:2]:
                    if i is not None:
                        harm[i] += jobs[k]['cost']
            left = {k:v for k,v in q.items() if k not in picked and k not in lost}
            result = search(t+1,left,actions+[plan],workers+[used],
                            [v+(i in used) for i,v in enumerate(loads)],harm,
                            critical+sum(jobs[k]['cost']==2 for k in lost),count+len(plan))
            if result:
                return result
        return None
    witness = search(0,{},[],[],[0]*3,[0]*8,0,0)
    return dict(seed=row['seed'],family=row['family'],nodes=nodes,witness=witness)


def report():
    root = ROOT/'integrations'/'continuity_d11'
    results = {}
    for study in ('D11','D12'):
        stamps = {int(k):v for block in json.loads((root/(study+'.json')).read_bytes())
                  for k,v in block['hashes'].items()}
        cases = []
        with gzip.open(root/(study+'.jsonl.gz'),'rb') as stream:
            for line in stream:
                row = json.loads(line)
                b.require(stamps.pop(row['seed'])==hashlib.sha256(line.rstrip(b'\n')).hexdigest(),'input')
                cases.append(find(row))
        b.require(len(cases)==256 and not stamps,'missing scenarios')
        print(study,len(cases),sum(x['witness'] is not None for x in cases),flush=True)
        results[study]=cases
    return results


if __name__=='__main__':
    path = Path(__file__).with_name('hindsight.json')
    data = (json.dumps(report(),indent=2,sort_keys=True)+'\n').encode()
    if sys.argv[1:]==['--record']:
        with path.open('xb') as out:
            out.write(data)
    b.require(path.read_bytes()==data,'diagnostic mismatch')
