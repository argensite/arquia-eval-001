"""Project-side C3 regression, including malformed evidence after a decision."""
import copy
import json
from pathlib import Path
import unittest

from experiments.c3_governance import c3

ROOT = Path(__file__).resolve().parent
HERE = ROOT / 'experiments' / 'c3_governance'
CASES = {r['id']: r for r in json.loads((HERE / 'cases_c3.json').read_text(encoding='utf-8'))}


class GovernanceTests(unittest.TestCase):
    def test_later_damage_cannot_erase_decision(self):
        for key, expected in [('V4', 'inadmissible'), ('V5', 'undetermined'), ('V6', 'admissible')]:
            for field, value in [('consequences', [{}]), ('consequences', [None]),
                                 ('evidence', ['verified']), ('consequences', 'unknown')]:
                with self.subTest(key=key, field=field, value=value):
                    record = copy.deepcopy(CASES[key])
                    record['execution'][field] = value
                    row = c3.report([record])['rows'][0]
                    self.assertEqual(row['evidence_verdict'], 'incomplete')
                    self.assertEqual(row['governance_verdict'], expected)
                    self.assertEqual(row['technical_outcome'], 'success')

    def test_breach_survives_incomplete_consequences(self):
        record = copy.deepcopy(CASES['R2'])
        record['execution']['consequences'] = [{}]
        row = c3.report([record])['rows'][0]
        self.assertIs(row['precaution_breach'], True)
        self.assertEqual(row['evidence_verdict'], 'incomplete')

    def test_missing_execution_preserves_prior_assessment(self):
        record = copy.deepcopy(CASES['V4'])
        record['execution'] = None
        row = c3.report([record])['rows'][0]
        self.assertEqual(row['governance_verdict'], 'inadmissible')
        self.assertEqual(row['evidence_verdict'], 'incomplete')
        self.assertEqual(row['technical_outcome'], 'unknown')
        self.assertIsNone(row['precaution_breach'])

    def test_missing_basis_does_not_erase_verified_observations(self):
        record = copy.deepcopy(CASES['V6'])
        record['decision']['checks'] = [{}]
        row = c3.report([record])['rows'][0]
        self.assertEqual(row['governance_verdict'], 'undetermined')
        self.assertEqual(row['evidence_verdict'], 'verified')

    def test_proportionality_is_tied_to_this_decision(self):
        for field, value in [('author', ' '), ('at', 3), ('at', True), ('at', 10),
                             ('rationale', ''), ('expected', 'none'), ('unsearched', [])]:
            with self.subTest(field=field):
                record = copy.deepcopy(CASES['V6'])
                record['decision']['scope_adequacy']['judgment'][field] = value
                self.assertEqual(c3.evaluate(record)['governance_verdict'], 'undetermined')
