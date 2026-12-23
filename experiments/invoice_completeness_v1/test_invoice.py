import unittest
from dataclasses import replace
from experiments.invoice_completeness_v1.run import (
    NOW, DAY, Receipt, digest, evaluate, report, scenarios)


class Completeness(unittest.TestCase):
    def test_matrix(self):
        result = evaluate(True)['reports']
        self.assertEqual({k: [(r['status'], r['total']) for r in rows]
                          for k, rows in result.items()},
                         {'A': [('complete', 60)], 'B': [('partial', 30)],
                          'C': [('complete', 30)], 'D': [('partial', 30), ('complete', 60)]})
        self.assertEqual(result['C'][0]['receipts'][-1]['source'], 'independent-confirmation')
        self.assertIsNone(result['C'][0]['next_review'])

    def test_controls(self):
        for scope, expected in [(False, (2, 0, 0, 0, 0)), (True, (0, 0, 2, 1, 15))]:
            data = evaluate(scope)['metrics']
            self.assertEqual(tuple(data[k] for k in ('premature', 'rejected_complete',
                'correct_partial', 'traceable_correction', 'coverage_queries')), expected)

    def test_dated_unchanged(self):
        partial = evaluate(True)['reports']['B'][0]
        self.assertEqual(partial['next_review'], '2026-12-24T09:00:00+00:00')
        again = report(scenarios()['B'][0], coverage=True, clock=NOW+DAY, previous=partial)
        self.assertEqual((again['status'], again['missing']), ('partial', ['C']))
        self.assertEqual(again['next_review'], '2026-12-25T09:00:00+00:00')

    def test_history(self):
        rows = evaluate(True)['reports']
        first, second = rows['D']
        self.assertEqual(first, rows['B'][0])
        self.assertEqual(second['previous'], digest(first))
        self.assertNotEqual(second['previous'], digest(dict(first, status='complete')))

    def test_invalid(self):
        a, b, c = scenarios()['A'][0]
        for coverage in (False, True):
            for bad in ((a,b,replace(c,value=0)), (a,b,a), (a,b,c,Receipt.make('D', 1))):
                with self.assertRaises(ValueError):
                    report(bad, coverage=coverage, clock=NOW)
