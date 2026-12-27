"""After-the-fact transport to known D6/D7 inputs. Never counted as new evidence."""
from collections import Counter
from pathlib import Path
import json
from trial import schedule, b, policy
import continuity


def run():
    results={}
    for series,base in [('D6',290000),('D7',300000)]:
        totals={}
        for f,family in enumerate(b.FAMILIES):
            for i in range(32 if series=='D6' else 64):
                seed=base+100*f+i
                ticks=b.generate(family,seed,True)
                for tick in ticks:
                    tick['register']={j['id']:(j['person'],None,False) for j in tick['arrivals']}
                for arm in ('candidate','reinforced','distribution'):
                    trace,_=schedule(arm,ticks,continuity)
                    totals.setdefault(arm,Counter()).update({k:v for k,v in trace['metrics'].items()
                                                            if type(v) is int})
        results[series]=totals
    return results


if __name__=='__main__':
    out=run()
    target=Path(__file__).with_name('transfer.json')
    raw=json.dumps(out,sort_keys=True,indent=2).encode()+b'\n'
    if target.exists():
        b.require(target.read_bytes()==raw,'historical transport')
    else:
        target.write_bytes(raw)
    for k,arms in out.items():
        for a,m in arms.items():
            print(k,a,[m[x] for x in ('served','worst','total','critical','peak_staff','wait_ticks')])
