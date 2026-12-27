"""Reproduce D1-D10 from the repository, checking exact portable traces."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def evidence():
    with gzip.open(ROOT/'traces.jsonl.gz','rb') as traces:
        for study in ('D8','D9','D10'):
            for block in json.loads((ROOT/(study+'.json')).read_bytes()):
                require(len(block['hashes'])==128,'block size')
                for seed,stamp in block['hashes'].items():
                    data=traces.readline().rstrip(b'\n')
                    require(hashlib.sha256(data).hexdigest()==stamp,seed)
                    row=json.loads(data)
                    require(str(row['seed'])==seed,'seed')
                    for arm in row['arms'].values():
                        m=arm['metrics']
                        require(len(arm['rounds'])==16 and len(m['loss'])==6 and
                                len(m['third'])==2 and len(m['staff'])==3,'incomplete evidence')
                    yield study,seed,data
        require(not traces.read(1),'surplus traces')


def command(*args):
    subprocess.run([sys.executable,'-B',*args],cwd=ROOT,check=True)


def verify(out,history):
    for line in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        require(Path(name).name==name and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name)
    if history:
        command('../distribution/run.py','--out',str(out/'D1-D3'))
        command('../shared_capacity/run.py')
        command('../shared_capacity/replay_planning.py')
    command('diagnose.py')
    command('transfer.py')
    command('-m','unittest','test_trial','test_robust','test_continuity')
    for name,script in [('D8','trial.py'),('D9','robust.py'),('D10','continuity.py')]:
        command(script,'--out',str(out/name))
    count=0
    for name,seed,data in evidence():
        require((out/name/(seed+'.json')).read_bytes()==data,seed)
        count+=1
    require(count==768,'missing evidence')
    print('Verified',count,'schedules. Reproduction is not a positive finding.')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path)
    parser.add_argument('--only-new',action='store_true',help='CI already replays D1-D7')
    args=parser.parse_args()
    if args.out:
        args.out.mkdir(exist_ok=False,parents=True)
        verify(args.out.resolve(),not args.only_new)
    else:
        with TemporaryDirectory() as folder:
            verify(Path(folder),not args.only_new)
