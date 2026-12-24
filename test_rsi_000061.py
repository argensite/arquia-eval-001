"""Synthetic evidence after Agent Link, A2A discussion 2434, comment 20599989."""
import copy
import unittest
import render_report as rr


def example():
    lead = [[1, 'wing', 'absent'], [2, 'zone', 'absent']]
    replacement = [[1, 'zone', 'absent'], [2, 'zone', 'absent']]
    return dict(format='arquia/paired-lookups/1', fictional=True, live=False,
                left=dict(before_route=lead, route=[[1, 'priority', 'hit']]),
                right=dict(before_route=replacement, route=[[1, 'priority', 'hit']]),
                reference=dict(before_route=dict(count=2, tally=[e[1:] for e in lead]),
                               route=dict(count=1, order=[['priority', 'hit']])))


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.t = example()
        self.ref = self.t['reference']['before_route']

    def row(self, side, phase='before_route'):
        text = rr.render_recorders(self.t)
        lines = [s for s in text.splitlines() if s.startswith(f'| {phase} | {side} |')]
        self.assertEqual(len(lines), 1, 'expected one evidence row per source')
        return lines[0][2:-2].split(' | ')[2:]

    def test_conflict(self):
        original = copy.deepcopy(self.t)
        self.assertEqual(self.row('left'), ['2', 'wing absent x1, zone absent x1',
                         '1 wing absent, 2 zone absent', 'match', 'match', 'unknown'])
        self.assertEqual(self.row('right'), ['2', 'zone absent x2', '1 zone absent, 2 zone absent',
                         'match', 'different', 'unknown'])
        self.assertEqual(self.row('reference'), ['2', 'tally: wing absent x1, zone absent x1',
                         'missing', '-', '-', '-'])
        self.assertEqual(self.row('right', 'route')[-3:], ['match'] * 3)
        self.assertEqual(original, self.t)

    def test_shared_edit(self):
        self.t['left'] = copy.deepcopy(self.t['right'])
        self.assertEqual(self.row('left'), self.row('right'))
        self.assertEqual(self.row('left')[1], 'zone absent x2')
        self.assertIn('wing absent x1', self.row('reference')[1])
        self.assertIn('A conflict alone cannot identify which source is wrong', rr.render_recorders(self.t))
        self.assertEqual(rr.compare_recorders(self.t)['before_route']['remainder'], 'unknown')

    def test_swap_and_shuffled_input(self):
        self.t['right']['before_route'] = [[2, 'wing', 'absent'], [1, 'zone', 'absent']]
        self.assertEqual(self.row('right')[2:], ['1 zone absent, 2 wing absent', 'match', 'match', 'unknown'])
        self.ref['order'] = list(self.ref['tally'])
        self.ref['tally'].reverse()
        self.assertEqual(self.row('left')[-1], 'match')
        self.assertEqual(self.row('right')[-1], 'different')
        self.assertEqual(self.row('reference')[2], '1 wing absent, 2 zone absent')
        del self.ref['tally']
        self.assertTrue(self.row('reference')[1].startswith('from order: '))

    def test_missing_and_empty(self):
        del self.t['left']['before_route']
        self.assertEqual(self.row('left'), ['missing'] * 3 + ['unknown'] * 3)
        self.assertEqual(self.row('right')[-3:], ['match', 'different', 'unknown'])
        self.t['left']['before_route'] = []
        self.assertEqual(self.row('left'), ['0', 'empty', 'empty', 'different', 'different', 'unknown'])

    def test_gap_and_outcome(self):
        self.ref['order'] = self.ref.pop('tally')
        self.t['right']['before_route'] = [[2, 'zone', 'hit'], [64, 'zone', 'absent']]
        self.assertEqual(self.row('right'), ['2', 'zone absent x1, zone hit x1',
                         '2 zone hit, 64 zone absent', 'match', 'different', 'unknown'])

    def test_no_invented_reference(self):
        del self.ref['tally']
        self.assertEqual(self.row('reference')[:3], ['2', 'missing', 'missing'])
        self.assertEqual(self.row('left')[-3:], ['match', 'unknown', 'unknown'])
        del self.t['reference']
        self.assertEqual(self.row('reference')[:3], ['missing'] * 3)
        self.assertEqual(self.row('right', 'route')[-3:], ['unknown'] * 3)

    def test_validation_first(self):
        self.t['right']['route'][0][1] = 'zone | fabricated'
        with self.assertRaises(ValueError):
            rr.render_recorders(self.t)
