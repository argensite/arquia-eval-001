"""One-command local verification. The held-out D7 is a separate run."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
out = Path(tempfile.mkdtemp(prefix='auditoria-',dir=root)) / 'D6'
for cmd in (['-m','unittest','test_study','test_replan','test_offline'],
            ['replan.py','D6',str(out)],['offline.py',str(out)]):
    subprocess.run([sys.executable,'-B',*cmd],cwd=root,check=True)
if json.loads((out/'summary.json').read_bytes()) != json.loads((root/'D6.json').read_bytes()):
    raise SystemExit('D6 difiere del resultado registrado')
for name in ['offline.json','retrospective.json','traces.json']:
    ref = root/'D6'/name
    if ref.exists() and ref.read_bytes() != (out/name).read_bytes():
        raise SystemExit('Diferencia en '+name)
print('D6 verificada',out)
