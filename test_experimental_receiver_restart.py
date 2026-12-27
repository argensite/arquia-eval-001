"""Exercise the opt-in synthetic receiver on every existing portability runner."""
from pathlib import Path
import subprocess
import sys
import unittest


class ReceiverRestart(unittest.TestCase):
    def test_trace(self):
        path = Path(__file__).resolve().parent/'integrations/receiver_restart/run.py'
        subprocess.run([sys.executable,'-B',str(path)],check=True,timeout=90)
