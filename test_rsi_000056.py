"""Project tests for historical expectations and Agent Link's synthetic mapping."""
import unittest
from pathlib import Path

import engine
import runner
import render_report as report


def example():
    def control(logs):
        return dict(supplied=['priority', 'wing', 'zone'], logs=logs, destination='north')
    return dict(format='agent-link/lookup-coverage/1', fictional=True, live=False,
                phases=['before_route', 'route'], controls={
                    'full': control(dict(before_route=[], route=[['priority', 'hit']])),
                    'late': control(dict(route=[['priority', 'hit']])),
                    'early': control(dict(before_route=[['wing', 'hit']])),
                    'off': control({}),
                    'absent': dict(supplied=['priority'], destination='north',
                                   logs=dict(before_route=[['wing', 'absent']], route=[]))})


class ReportTests(unittest.TestCase):
    def test_expectations(self):
        cases = runner.load_cases(Path(__file__).with_name('cases.json'))
        for cls in (engine.Gate, engine.ReceiptRenewal):
            results = runner.evaluate(cls, cases)
            self.assertEqual(len(results), len(cases))
            for case, result in zip(cases, results):
                self.assertEqual(result.get('expected'), case['expect'])
                self.assertIsNot(result.get('expected'), case['expect'])
            self.assertEqual(all(r['passed'] for r in results), cls is engine.Gate)

    def test_failed_case(self):
        case = dict(id='example', events=[dict(op='timeout')], expect=dict(dispatches=1))
        result = runner.evaluate(engine.Gate, [case])[0]
        self.assertFalse(result['passed'])
        self.assertEqual(result.get('expected'), case['expect'])
        self.assertEqual(result['mismatches']['dispatches'], dict(expected=1, actual=0))

    def test_windows(self):
        self.assertTrue(hasattr(report, 'lookup_projection'))
        trace = example()
        trace['controls']['late']['lookups'] = {'wing': 'no_lookup'}
        rows = report.lookup_projection(trace)
        self.assertEqual([rows[k]['lookups']['wing'] for k in trace['controls']],
                         ['no_lookup', 'unknown', ['hit'], 'unknown', ['absent']])
        self.assertEqual(rows['early']['lookups']['priority'], 'unknown')
        self.assertIn('late | priority, wing, zone | before_route | hit | unknown | unknown | north',
                      report.render_lookups(trace))

    def test_invalid(self):
        self.assertTrue(hasattr(report, 'lookup_projection'))
        for bad in (None, {'extra': []}, {'route': None}, {'route': [['zone', 'absent']]}):
            trace = example()
            trace['controls']['late']['logs'] = bad
            with self.assertRaises(ValueError):
                report.lookup_projection(trace)
        for field in ('live', 'fictional'):
            trace = example()
            trace[field] = not trace[field]
            with self.assertRaises(ValueError):
                report.lookup_projection(trace)

    def test_flat(self):
        self.assertTrue(hasattr(report, 'lookup_projection'))
        obs = {k: dict(lookups=v, destination='north') for k, v in
               [('ordinary_code', []), ('read_and_discard', [['wing', 'hit'], ['wing', 'hit']]),
                ('unobserved', None)]}
        rows = report.lookup_projection(dict(format='agent-link/lookup-observation/1',
             fictional=True, live=False, records=[dict(supplied=['wing'], observations=obs)]))
        self.assertEqual(rows['1/ordinary_code']['lookups']['wing'], 'no_lookup')
        self.assertEqual(rows['1/read_and_discard']['lookups']['wing'], ['hit', 'hit'])
        self.assertEqual(rows['1/unobserved']['lookups']['wing'], 'unknown')
