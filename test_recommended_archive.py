"""Guard the public_base() interface used by existing offline EVAL clients."""
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parent
PROJECT = "https://github.com/argensite/arquia-eval-001"


def recommended(guide):
    pins = set(re.findall(re.escape(PROJECT) + r"/archive/([a-f0-9]{40})\.zip", guide))
    if len(pins) != 1:
        raise ValueError("ambiguous archive")
    pin = pins.pop()
    if f"{PROJECT}/blob/{pin}/CHECKSUMS.sha256" not in guide:
        raise ValueError("unbound manifest")
    return pin


class PublicDownload(unittest.TestCase):
    def test_guide_matches_index(self):
        guide = (ROOT / "QUICKSTART.md").read_text(encoding="utf-8")
        index = json.loads((ROOT / "evaluacion/index.json").read_bytes())
        release, = [v for v in index["materials"] if v["id"] == index["current"]["evaluator"]]
        self.assertEqual(recommended(guide), release["commit"])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            recommended(guide + "\n" + PROJECT + "/archive/" + "0"*40 + ".zip")
