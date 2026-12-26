"""R5 regression. Independent truth table oracle over four partial observations."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import unittest

from experiments.c3_governance.c3 import evaluate

FIELDS = ('within_scope', 'monitored', 'abort_fired', 'effect')
SOURCE = Path(__file__).parent / 'experiments/c3_governance/cases_c3.json'
R5 = next(r for r in json.loads(SOURCE.read_bytes()) if r['id'] == 'R5')


class PartialEvidenceTests(unittest.TestCase):
    def test_grid(self):
        complete = {}
        for bits in product((True, False), repeat=4):
            scope, monitored, abort, effect = bits
            complete[bits] = not scope or not monitored or (abort and effect)
        for bits in product((True, False, None), repeat=4):
            record = deepcopy(R5)
            missing = []
            for key, value in zip(FIELDS, bits):
                if value is None:
                    missing.append(key)
                    del record['execution'][key]
                else:
                    record['execution'][key] = value
            answers = {v for pattern, v in complete.items()
                       if all(a is None or a is b for a, b in zip(bits, pattern))}
            expected = answers.pop() if len(answers) == 1 else None
            row = evaluate(record)
            with self.subTest(bits=bits):
                self.assertIs(row['precaution_breach'], expected)
                self.assertEqual(row['governance_verdict'], 'undetermined')
                self.assertEqual(row['evidence_verdict'],
                                 'incomplete' if 'effect' in missing else 'unverified')
                if missing:
                    self.assertEqual(row['precaution_missing'], missing)
                    self.assertTrue(row['precaution_reason'])
                else:
                    self.assertNotIn('precaution_missing', row)

    def test_r5_and_guards(self):
        record = deepcopy(R5)
        del record['execution']['monitored']
        self.assertIs(evaluate(record)['precaution_breach'], True)
        self.assertEqual(evaluate(record)['precaution_reason'], 'abort_and_effect')
        for field, value in [('executed', False), ('executed', 1), ('monitored', 0),
                             ('monitored', None), ('monitored', 'false'), ('effect', [])]:
            with self.subTest(field=field, value=value):
                modified = deepcopy(record)
                modified['execution'][field] = value
                self.assertIsNone(evaluate(modified)['precaution_breach'])
        del record['decision']['constraints']['monitor']
        self.assertIsNone(evaluate(record)['precaution_breach'])

    def test_no_inference_without_valid_precaution(self):
        record = deepcopy(R5)
        del record['execution']['monitored']
        for changes in ({'precaution_at': 11}, {'precaution_at': 2},
                        {'basis': 'known'}, {'constraints': None}):
            modified = deepcopy(record)
            modified['decision'].update(changes)
            self.assertIsNone(evaluate(modified)['precaution_breach'])
