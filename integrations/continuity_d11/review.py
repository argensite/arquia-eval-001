"""Post hoc comparisons. These 256 historical scenarios never enter prospective scores."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import d11
import d12
import trial

ROOT = Path(__file__).resolve().parent


def compare(a, b, ticks):
    x, y = a['metrics'], b['metrics']
    jobs = {j['id']:j for z in ticks for j in z['arrivals']}
    reg = {int(k):v for z in ticks for k,v in z['register'].items()}
    first = next((t for t,(u,v) in enumerate(zip(a['actions'],b['actions']))
                  if dict(u)!=dict(v)), None)
    new = sorted(set(x['missed_tickets'])-set(y['missed_tickets']))
    lost = [] if first is None else sorted(dict(b['actions'][first]).keys()-dict(a['actions'][first]).keys())
    return dict(first=first, deferred=lost, new_misses=[
        dict(ticket=k,registration=reg[k],arrival=jobs[k]['arrival'],deadline=jobs[k]['deadline'],
             cost=jobs[k]['cost'],direct=k in lost,later=jobs[k]['arrival']>first) for k in new],
        **{k:[i-j for i,j in zip(x[k],y[k])] for k in ('loss','third','waits','staff','effort')},
        **{k:x[k]-y[k] for k in ('critical','served','total','worst','promised','unauthorized')})


def replay():
    cases = []
    with gzip.open(ROOT.parent/'causal_capacity'/'traces.jsonl.gz','rb') as stream:
        for line in stream:
            row = json.loads(line)
            if row['seed']<810000:
                continue
            base = row['arms']['reinforced']
            ticks = row['ticks']
            for tick in ticks:
                tick['register'] = {int(k):v for k,v in tick['register'].items()}
            case = dict(seed=row['seed'],D10=compare(row['arms']['candidate'],base,ticks))
            for name, policy in [('D11',d11),('D12',d12.Controller())]:
                case[name] = compare(trial.schedule('candidate',ticks,policy)[0],base,ticks)
            cases.append(case)
    trial.b.require(len(cases)==256,'incomplete D10')
    return cases


if __name__=='__main__':
    rows = replay()
    data = (json.dumps(rows,sort_keys=True,indent=2)+'\n').encode()
    path = ROOT/'retrospective.json'
    if sys.argv[1:]==['--record']:
        with path.open('xb') as out:
            out.write(data)
    trial.b.require(data==path.read_bytes(),'historical comparison')
    for name in ('D10','D11','D12'):
        print(name,Counter(k for r in rows for k in ('third','loss','waits','effort')
                           if max(r[name][k])>0))
