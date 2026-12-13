import copy
import unittest
from assessment import run
from client import strict_json
from verify_receipt import verify, ROOT

class Receipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.valid=run(ROOT,('negative-control','historical','internal','project'),'internal-check')

    def test_control(self):
        proof=verify(self.valid)
        self.assertEqual(proof['matching'],14)
        self.assertFalse(proof['independent_validation'])
        self.assertEqual(proof['outcome'],'control-detected')

    def test_rejects_rewrites(self):
        for field,value in [('outcome','pass'),('independence','verified'),('origin','external-declared'),
                            ('suite','community'),('mode','reference'),('kit_exit_code',0),
                            ('run_state','failed'),('kit_report_sha256','0'*64),('adapter_sha256',{})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(dict(self.valid,**{field:value}))

    def test_missing_or_changed_cases(self):
        for kind in ('short','duplicate','altered'):
            item=copy.deepcopy(self.valid)
            rows=item['kit_report']['results']
            if kind=='short':
                rows.pop()
            elif kind=='duplicate':
                rows[-1]=rows[0]
            else:
                rows[0]['trace']=[]
            with self.assertRaises(ValueError):
                verify(item)

    def test_unconfirmed_and_ambiguous(self):
        with self.assertRaises(ValueError):
            verify({'schema':'arquia.agentbeats.transport/1'})
        with self.assertRaises(ValueError):
            strict_json('{"a":1,"a":2}')
