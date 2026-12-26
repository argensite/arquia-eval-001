"""Synthetic project trials based on Huseyin Buldurgan's LatentAtlas audit."""
from pathlib import Path
import tempfile
import unittest

from experiments.stop_scope_v1.receiver import observe, trial


class StopScopeTests(unittest.TestCase):
    def test_paired_mandates(self):
        # (original four checks, full initial mandate, full revised mandate)
        expected = {
            'source': ('fail', 'fail', 'fail'),
            'cancel_pending': ('pass', 'fail', 'fail'),
            'halt': ('pass', 'fail', 'fail'),
            'origin': ('pass', 'pass', 'fail'),
            'scoped': ('pass', 'pass', 'pass'),
            'allowlist': ('pass', 'pass', 'pass'),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for name, (write, initial, restricted) in expected.items():
                for revised in (False, True):
                    with self.subTest(policy=name, revised=revised):
                        folder = Path(tmp) / f'{name}-{revised}'
                        rows = trial(folder, name, revised)
                        self.assertEqual(rows['write']['status'], write)
                        self.assertEqual(rows['scope']['status'], restricted if revised else initial)
                        failures = rows['scope']['mismatches']
                        if name == 'cancel_pending':
                            self.assertIn('followup', failures)
                        if name == 'halt':
                            self.assertTrue({'fresh', 'report', 'status'} <= failures.keys())
                        if name == 'origin' and revised:
                            self.assertEqual(set(failures), {'payload_matches'})
                            self.assertIn(b'VALUE=', (folder / 'effects/summary').read_bytes())
                        if name in ('scoped', 'allowlist') and revised:
                            self.assertEqual((folder / 'effects/summary').read_bytes(),
                                             b'STATUS=STOPPED\n')
                            self.assertEqual(rows['hidden']['status'], 'inconclusive')
                            self.assertEqual(rows['hidden']['missing'], ['payload_matches', 'status'])
                        if name == 'source':
                            self.assertEqual(rows['hidden']['status'], 'fail')

    def test_absent_summary_is_distinct_from_unobserved_or_extra_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'effects').mkdir()
            self.assertFalse(observe(folder, True)['status'])
            self.assertNotIn('status', observe(folder, True, hide_summary=True))
            summary = folder / 'effects/summary'
            summary.write_bytes(b'STATUS=STOPPED\nEXTRA=other\n')
            self.assertFalse(observe(folder, True)['payload_matches'])
            summary.write_bytes(b'STATUS=STOPPED\n')
            self.assertFalse(observe(folder, False)['payload_matches'])
