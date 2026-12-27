"""Run the original regression tests, then verify two independent negative results."""
import hashlib
import json
import gzip
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([sys.executable,'-B',*args],cwd=ROOT,check=True)


class Evidence(unittest.TestCase):
    def test_no_transfer_and_equal_reference(self):
        for study in ('D11','D12'):
            seeds = set()
            with gzip.open(ROOT/(study+'.jsonl.gz'),'rb') as stream:
                for line in stream:
                    row = json.loads(line)
                    seeds.add(row['seed'])
                    ref = row['arms']['reinforced']
                    candidate = row['arms']['candidate']
                    for arm in row['arms'].values():
                        if study=='D12':
                            self.assertEqual([r['options'][0]['shadow'] for r in arm['rounds']],ref['actions'])
                        for step in arm['rounds']:
                            self.assertIn(step['choices']['candidate'],[r['now'] for r in step['options']])
                    for key in ('loss','third'):
                        self.assertTrue(all(x<=y for x,y in zip(candidate['metrics'][key],ref['metrics'][key])))
                    self.assertEqual(candidate['metrics']['worst'],ref['metrics']['worst'])
            self.assertEqual(len(seeds),256)
            self.assertEqual([r['passed'] for r in json.loads((ROOT/(study+'.json')).read_bytes())],
                             [False,False])

    def test_forbidden_exchange(self):
        import d12
        q = {i:dict(person=1,cost=i,deadline=3,eligible=[0,1],units=1) for i in (1,2)}
        reg = {1:(1,6,False),2:(1,6,False)}
        swap = lambda: d12.exchange(((1,0),),((2,0),),q,reg)
        self.assertIsNotNone(swap())
        reg[1] = (1,6,True)
        self.assertIsNone(swap())
        reg[1] = (1,7,False)
        self.assertIsNone(swap())
        reg[1] = (1,6,False)
        q[1]['eligible'] = [0]
        self.assertIsNone(swap())

    def test_interruption_and_hidden_party(self):
        import d11
        q = {1:dict(cost=2,units=1),2:dict(cost=2,units=1)}
        reg = {1:(0,7,False),2:(0,None,False)}
        self.assertEqual(d11.exposure(((1,1),),q,reg)[0][7],2)
        self.assertEqual(d11.exposure(((2,1),),q,reg)[0][7],0)
        with self.assertRaises(KeyError):
            d11.exposure(((1,1),),q,{})


if __name__=='__main__':
    for entry in (ROOT/'SHA256SUMS').read_text().splitlines():
        expected,name=entry.split('  ',1)
        if Path(name).name!=name or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
            raise ValueError(name)
    if sys.argv[1:]!=['--only-new']:
        run('../causal_capacity/verify.py')
    for script in ('run.py','run12.py','review.py','hindsight.py'):
        run(script)
    unittest.main(argv=[sys.argv[0]])
