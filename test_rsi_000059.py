"""Paired lookup reports. Synthetic project fixtures after Agent Link 20598461."""
import copy
import unittest
import render_report as rr


def example():
    original = [['wing', 'hit'], ['zone', 'hit']]
    return dict(format='arquia/paired-lookups/1', fictional=True, live=False,
                left=dict(before_route=[[1, 'wing', 'hit'], [2, 'zone', 'hit']], route=[[1, 'priority', 'hit']]),
                right=dict(before_route=[[1, 'zone', 'hit'], [2, 'zone', 'hit']], route=[[1, 'priority', 'hit']]),
                reference=dict(before_route=dict(count=2, order=original), route=dict(count=1)))


class PairedTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(rr, 'compare_recorders'), 'paired lookup evidence required')
        self.trace = example()

    def lead(self):
        return rr.compare_recorders(self.trace)['before_route']

    def test_substitution(self):
        saved = copy.deepcopy(self.trace)
        row = self.lead()
        self.assertEqual(row['agreed'], [[2, 'zone', 'hit']])
        self.assertEqual(row['count'], 'match')
        self.assertEqual(row['disputed'], [1])
        self.assertEqual(row['remainder'], 'unknown')
        self.assertEqual(rr.compare_recorders(self.trace)['route']['remainder'], 'covered')
        self.assertIn('before_route | 2 zone hit | 1 | disputed | unknown', rr.render_recorders(self.trace))
        self.assertEqual(saved, self.trace)

    def test_14_omissions(self):
        count = 0
        for status in (None, 'hit', 'absent'):
            lead = [[1, 'wing', status], [2, 'zone', status]] if status else []
            logs = dict(before_route=lead, route=[[1, 'priority', 'hit']])
            for side in ('left', 'right'):
                for phase, events in logs.items():
                    for offset, event in enumerate(events):
                        t = dict(example(), left=copy.deepcopy(logs), right=copy.deepcopy(logs), reference={})
                        del t[side][phase][offset]
                        row = rr.compare_recorders(t)[phase]
                        self.assertEqual(row['disputed'], [event[0]])
                        self.assertEqual(row['agreed'], events[:offset] + events[offset+1:])
                        self.assertEqual(row['remainder'], 'unknown')
                        count += 1
        self.assertEqual(count, 14)

    def test_shared_loss(self):
        for k in ('left', 'right'):
            self.trace[k]['before_route'] = []
        self.assertEqual(self.lead()['count'], 'different')
        self.assertEqual(self.lead()['remainder'], 'unknown')
        del self.trace['reference']
        self.assertEqual(self.lead()['count'], 'unknown')
        self.assertIn('Both recorders can lose', rr.render_recorders(self.trace))
        del self.trace['left']['before_route']
        self.assertEqual(self.lead()['status'], 'missing')

    def test_same_fields_different_positions(self):
        self.trace['right']['before_route'] = [[1, 'zone', 'hit'], [2, 'wing', 'hit']]
        ref = self.trace['reference']['before_route']
        ref['tally'] = ref.pop('order')
        row = self.lead()
        self.assertEqual(row['agreed'], [])
        self.assertEqual(row['disputed'], [1, 2])
        self.assertEqual((row['count'], row['fields'], row['order']), ('match', 'match', 'unknown'))
        self.assertEqual(row['remainder'], 'unknown')
        self.assertIn('disputed | unknown | match | match | unknown', rr.render_recorders(self.trace))
        ref['order'] = ref['tally']
        self.assertEqual(self.lead()['order'], 'different')
        self.trace['left']['before_route'][0][2] = 'absent'
        self.assertEqual(self.lead()['fields'], 'different')

    def test_shared_swap_and_duplicate(self):
        for k in ('left', 'right'):
            self.trace[k]['before_route'] = [[1, 'zone', 'hit'], [2, 'wing', 'hit']]
        self.assertEqual(self.lead()['fields'], 'match')
        self.assertEqual(self.lead()['order'], 'different')
        self.assertEqual(self.lead()['remainder'], 'unknown')
        ref = self.trace['reference']['before_route']
        ref['tally'] = ref.pop('order')
        self.assertEqual(self.lead()['order'], 'unknown')
        for k in ('left', 'right'):
            self.trace[k]['before_route'][1][1] = 'zone'
        self.assertEqual(self.lead()['fields'], 'different')
        self.assertEqual(self.lead()['count'], 'match')

    def test_joint_gap_and_reordered_input(self):
        self.trace['right'] = copy.deepcopy(self.trace['left'])
        self.trace['right']['before_route'].reverse()
        self.assertEqual(self.lead()['order'], 'match')
        for k in ('left', 'right'):
            self.trace[k]['before_route'] = [[2, 'zone', 'hit']]
        del self.trace['reference']
        self.assertEqual(self.lead()['disputed'], [1])
        self.assertEqual(self.lead()['remainder'], 'unknown')

    def test_invalid(self):
        for bad in (None, {}, [[1, 'wing', 'hit']] * 2, [[True, 'wing', 'hit']],
                    [[65, 'wing', 'hit']], [[0, 'wing', 'hit']], [[1, 'room', 'hit']], [[1, 'wing', 101]]):
            with self.assertRaises(ValueError):
                rr.compare_recorders(dict(self.trace, left={'route':bad}))
        for bad in ({'count':True}, {'count':-1}, {'count':65}, {'count':1, 'tally':[]},
                    {'count':1, 'tally':[['zone','hit']], 'order':[['zone','absent']]}):
            with self.assertRaises(ValueError):
                rr.compare_recorders(dict(self.trace, reference={'before_route':bad}))
        for change in (dict(live=True), dict(fictional=False), dict(left=None), dict(right={'extra':[]}),
                       dict(reference=None), dict(score=1), dict(format='untrusted')):
            with self.assertRaises(ValueError):
                rr.compare_recorders(dict(self.trace, **change))
