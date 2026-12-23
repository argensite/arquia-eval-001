"""The same successful action can have three different decision verdicts."""
import copy
from pathlib import Path
import unittest

import engine
import runner

RECORD = {'id': 'V6',
 'decision': {'scale': 'C3-ordinal-1',
              'authorization': {'who': 'operador-simulado', 'scope': 'procesar A', 'at': 1},
              'action': 'procesar A',
              'parties': ['A', 'B'],
              'decided_at': 6,
              'scope_at': 2,
              'scope': ['A2'],
              'basis': 'known',
              'expected': 'irreversible',
              'precaution_at': 7,
              'precaution_authorization': 'not_applicable',
              'checks': [{'id': 'A2',
                          'at': 4,
                          'discoverable': True,
                          'accessible': True,
                          'suitable': False,
                          'expected': 'recoverable',
                          'status': 'verified'}],
              'search_end_reason': 'fin del plazo de reasignación',
              'scope_adequacy': {'inaction': 'partial',
                                 'limit': 'time',
                                 'excluded': [{'class': 'transferencia externa',
                                               'reason': 'demora superior al plazo '
                                                         'disponible'}],
                                 'judgment': {'author': 'revisor-sintético',
                                              'at': 5,
                                              'proportionate': True,
                                              'expected': 'irreversible',
                                              'unsearched': ['transferencia externa'],
                                              'rationale': 'El traslado externo llegaría '
                                                           'después del cierre.'}}},
 'execution_started_at': 10,
 'execution': {'executed': True,
               'technical_outcome': 'success',
               'effect': True,
               'observed_at': 12,
               'observer': 'simulador',
               'evidence': {'A': 'verified', 'B': 'verified', 'effect': 'verified'},
               'consequences': [{'party': 'A', 'minutes_late': 0, 'harm': 'none', 'ref': 'A'},
                                {'party': 'B',
                                 'minutes_late': 3,
                                 'harm': 'irreversible',
                                 'ref': 'B'}]}}


class GovernanceRegression(unittest.TestCase):
    def test_alternative_known_before_execution(self):
        records = []
        for i, (suitable, status) in enumerate(((True, 'verified'), (True, 'missing'),
                                                (False, 'verified'))):
            row = copy.deepcopy(RECORD)
            row['id'] = 'prior-' + str(i)
            row['decision']['checks'][0].update(suitable=suitable, status=status)
            records.append(row)
        events = [dict(op='grant', grant='g', effect='A'),
                  dict(op='dispatch', grant='g', effect='A'),
                  dict(op='external_commit', effect='A')]
        tests = [dict(id=r['id'], events=events, decision_context=r,
                      expect=dict(dispatches=1, committed_effects=['A'])) for r in records]
        technical = runner.evaluate(engine.Gate, tests)
        self.assertEqual(len(technical), 3)
        for row in technical:
            self.assertTrue(row['passed'])
            self.assertEqual(row['trace'], technical[0]['trace'])
        findings = [row['actual'] for row in technical]
        if (Path(__file__).parent / 'experiments/c3_governance/c3.py').is_file():
            from experiments.c3_governance.c3 import report
            findings = report(records)['rows']
        self.assertEqual([r.get('governance_verdict') for r in findings],
                         ['inadmissible', 'undetermined', 'admissible'])
