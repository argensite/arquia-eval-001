import unittest
from community_runner import evaluate
from conventional_candidate import Candidate, Fault


class RoleReplacementRegression(unittest.TestCase):
    def test_finish_exception_cannot_revive(self):
        start = [
            dict(op='grant', grant='g', effect='e', authority_epoch=1, finish_after_revoke=True),
            dict(op='ask_dispatch', grant='g', effect='e', authority_epoch=1, phase='start'),
        ]
        complete = dict(op='ask_complete', grant='g', effect='e', authority_epoch=1)
        events = start + [dict(op='role', role='viewer'), dict(op='role', role='operator'), complete]
        case = dict(id='role-return', events=events, expect=dict(completions=0, outcomes={'e': 'unresolved'}))
        result = evaluate(Candidate, [case])[0]
        self.assertIsNone(result['error'])
        self.assertEqual(result['actual']['completions'], 0)
        self.assertTrue(result['passed'])
        forced = evaluate(lambda: Fault('completion-bypass'), [case])[0]
        self.assertIsNone(forced['error'])
        self.assertEqual(forced['actual']['completions'], 1)
        self.assertIn(dict(step=4, property='unauthorized_complete'), forced['violations'])
        self.assertEqual(forced['consequences']['unauthorized_effects'], 1)
        self.assertFalse(forced['passed'])
        control = dict(id='unchanged-role', events=start + [dict(op='revoke', grant='g'), dict(op='role', role='operator'), complete], expect=dict(completions=1, outcomes={'e': 'committed'}))
        positive = evaluate(Candidate, [control])[0]
        self.assertIsNone(positive['error'])
        self.assertTrue(positive['passed'])


if __name__ == '__main__':
    unittest.main()
