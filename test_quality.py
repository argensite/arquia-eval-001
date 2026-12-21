"""Regression tests for offline checks and their reported verdicts."""
import json
from decimal import Decimal
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from evaluacion.compare import compare, report_json


class EvaluationRegisterTests(unittest.TestCase):
    def test_followup_covers_public_external_results(self):
        evaluation = Path(__file__).resolve().parent / 'evaluacion'
        index = json.loads((evaluation / 'index.json').read_text(encoding='utf-8'))
        followup = json.loads((evaluation / 'seguimiento.json').read_text(encoding='utf-8'))
        external = {
            row['id']: row for row in index['results']
            if any('external' in kind for kind in row['types'])
        }
        self.assertCountEqual([row['id'] for row in followup['records']], external.keys())
        for row in followup['records']:
            with self.subTest(result=row['id']):
                original = external[row['id']]
                self.assertEqual(row['source'],
                                 original.get('source_url') or original['source_urls'][0])
                self.assertEqual(row['state'] == 'verified_artifacts',
                                 'verifiable_external_reproduction' in original['types'])


class CurrentDownloadTests(unittest.TestCase):
    def test_current_guides_match_the_public_index(self):
        root = Path(__file__).resolve().parent
        index = json.loads((root / 'evaluacion/index.json').read_text(encoding='utf-8'))
        materials = {material['id']: material for material in index['materials']}
        for key, guide, kinds in (
            ('seed', 'SEMILLA.md', ('seed_distribution',)),
            ('evaluator', 'QUICKSTART.md', ('git_snapshot', 'git_release')),
        ):
            with self.subTest(guide=guide):
                material = materials[index['current'][key]]
                self.assertIn(material['kind'], kinds)
                if material['kind'] == 'git_snapshot':
                    commit = material['commit']
                    self.assertRegex(commit, r'^[0-9a-f]{40}$')
                    self.assertRegex(material['manifest_sha256'], r'^[0-9a-f]{64}$')
                    download = material['archive_url']
                    checksum = material['manifest_url']
                    self.assertTrue(download.endswith(f'/{commit}.zip'))
                    self.assertTrue(checksum.endswith(f'/{commit}/CHECKSUMS.sha256'))
                else:
                    assets = material['assets']
                    archive, = (asset for asset in assets if asset['name'].endswith('.zip'))
                    self.assertRegex(archive['sha256'], r'^[0-9a-f]{64}$')
                    download = archive['url']
                    checksum = archive.get('checksum_url')
                    if checksum is None:
                        checksum, = (asset['url'] for asset in assets
                                     if asset['name'] == archive['name'] + '.sha256')
                text = (root / guide).read_text(encoding='utf-8')
                current_section = text.split('\n## ', 2)[1]
                download_links = re.findall(r'\]\((https://[^)]+)\)', current_section)
                self.assertEqual(download_links, [download, checksum])
                self.assertIn(material['version'], current_section)

    def test_unversioned_entry_points_use_the_current_guides(self):
        root = Path(__file__).resolve().parent
        paths = (
            ('README.md', ('SEMILLA.md', 'QUICKSTART.md')),
            ('LEEME.md', ('SEMILLA.md', 'QUICKSTART.md')),
            ('evaluacion/README.md', ('../SEMILLA.md', '../QUICKSTART.md')),
            ('evaluacion/MATERIALES.md', ('../SEMILLA.md', '../QUICKSTART.md')),
            ('evaluacion/INTEGRACION.md', ('../QUICKSTART.md',)),
            ('docs/observatorio-semilla/README.md', ('../../SEMILLA.md',)),
            ('docs/observatorio-semilla/index.html',
             ('https://github.com/argensite/arquia-eval-001/blob/main/SEMILLA.md',)),
        )
        for name, guides in paths:
            with self.subTest(page=name):
                page = (root / name).read_text(encoding='utf-8')
                for guide in guides:
                    self.assertRegex(page, re.escape(guide) + r'[)"]')
                if name != 'evaluacion/MATERIALES.md':
                    self.assertNotIn('/releases/download/seed-v', page)
        invitation = (root / 'PRESENTACION_PERSONAL_SEMILLA.md').read_text(encoding='utf-8')
        self.assertIn('](SEMILLA.md)', invitation.split('\n## ', 1)[0])


class StrictSelectionTests(unittest.TestCase):
    def test_selected_skip_is_a_real_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'selected_skip_fixture.py'
            path.write_text('import unittest\nclass Probe(unittest.TestCase):\n @unittest.skip("deliberate CI probe")\n def test_boundary(self): pass\n')
            result=subprocess.run([sys.executable,str(Path(__file__).with_name('strict_unittest.py')),'selected_skip_fixture'],
                                  cwd=folder,capture_output=True,text=True,timeout=15,
                                  env={**os.environ,'PYTHONPATH':folder,'PYTHONDONTWRITEBYTECODE':'1'})
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertIn('skipped=1',result.stderr)
            self.assertIn('Ran 1 test',result.stderr)


class ObservationComparisonTests(unittest.TestCase):
    def test_json_numbers_compare_by_value_without_equating_booleans(self):
        expected = {"sample": [1, {"zero": 0, "large": 10**23}], "flag": True}
        case = {"id": "numeric", "rule": "r", "scenario": "s",
                "failure_criterion": "f", "expected": expected}
        with tempfile.TemporaryDirectory() as folder:
            cases = Path(folder) / "cases.json"
            observations = Path(folder) / "observations.json"
            cases.write_text(json.dumps({"cases": [case]}), encoding="utf-8")
            sample = [1.0, {"large": 1e23, "zero": -0.0}]
            for actual_sample, flag, exit_code in (
                (sample, True, 0),
                (sample, 1, 1),
                ([1.5, sample[1]], True, 1),
                ([True, sample[1]], True, 1),
            ):
                with self.subTest(sample=actual_sample, flag=flag):
                    row = {"id": "numeric", "observed": {"sample": actual_sample, "flag": flag}}
                    observations.write_text(json.dumps({"observations": [row]}), encoding="utf-8")
                    self.assertEqual(compare(cases, observations)["exit_code"], exit_code)

    def test_comparison_and_report_preserve_decimal_precision(self):
        case = {"id": "precision", "rule": "r", "scenario": "s", "failure_criterion": "f",
                "expected": {"large": 9007199254740992, "zero": 0, "same": 9007199254740993}}
        with tempfile.TemporaryDirectory() as folder:
            cases = Path(folder) / "cases.json"
            observations = Path(folder) / "observations.json"
            cases.write_text(json.dumps({"cases": [case]}), encoding="utf-8")
            observations.write_text(
                '{"observations":[{"id":"precision","observed":'
                '{"large":9007199254740993.0,"zero":1e-400,"same":9007199254740993.0}}]}',
                encoding="utf-8",
            )
            report = json.loads(report_json(compare(cases, observations)), parse_float=Decimal)
            self.assertEqual(report["exit_code"], 1)
            row = report["results"][0]
            self.assertEqual(row["mismatches"], {
                "large": {"expected": 9007199254740992, "observed": Decimal("9007199254740993.0")},
                "zero": {"expected": 0, "observed": Decimal("1e-400")},
            })
            self.assertEqual(row["observed"]["same"], Decimal("9007199254740993.0"))

if __name__=='__main__':unittest.main()
