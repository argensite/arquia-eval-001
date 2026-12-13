"""Compare two historical reports as data. No external code is loaded."""
import hashlib
import json
import sys
from pathlib import Path

def unique(pairs):
    obj=dict(pairs)
    if len(obj)!=len(pairs):
        raise ValueError('duplicate key')
    return obj

def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    p=Path(path)
    if not p.is_file() or p.is_symlink() or p.stat().st_size>4*1024*1024:
        raise ValueError('invalid input')
    raw=p.read_bytes()
    obj=json.loads(raw,object_pairs_hook=unique)
    signature=obj.pop('report_sha256')
    if sha(canonical(obj))!=signature:
        raise ValueError('report digest mismatch')
    rows=obj['results']
    if (obj['protocol']!='ARQUIA-EVAL-001' or not rows or len(rows)!=obj['total']
            or len({r['id'] for r in rows})!=len(rows)
            or any(type(r['passed']) is not bool for r in rows)
            or sum(r['passed'] for r in rows)!=obj['passed']
            or obj['exit_code']!=int(obj['passed']!=obj['total'])):
        raise ValueError('inconsistent report')
    return obj,sha(raw)

def compare(left,right):
    a,src=read(left)
    b,dest=read(right)
    for key in ('protocol','version','candidate','cases_sha256','runner_sha256','verifier_sha256','adapter_file_sha256'):
        if a[key]!=b[key]:
            raise ValueError('incomparable instruments')
    if a['measurement']['files']!=b['measurement']['files']:
        raise ValueError('different measured sources')
    equal=canonical(a['results'])==canonical(b['results'])
    errors=any(row['error'] is not None for d in [a,b] for row in d['results'])
    return dict(state='inconclusive' if errors else ('equal' if equal else 'diverged'),
                input_sha256=[src,dest],row_sha256=[sha(canonical(d['results'])) for d in [a,b]],
                totals=[a['total'],b['total']],authenticity='not established')

if __name__=='__main__':
    try:
        if len(sys.argv)!=3:
            raise ValueError('expected two paths')
        verdict=compare(*sys.argv[1:])
        print(json.dumps(verdict,indent=2))
        sys.exit({'equal':0,'diverged':1,'inconclusive':2}[verdict['state']])
    except (OSError,ValueError,TypeError,KeyError,RecursionError,AttributeError) as exc:
        print(json.dumps(dict(state='inconclusive',reason=type(exc).__name__)))
        sys.exit(2)
