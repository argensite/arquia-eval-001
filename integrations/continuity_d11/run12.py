from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import d11
import d12
from run import execute

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--out',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        if args.out:
            args.out.mkdir(exist_ok=False)
        execute('D12',(1210000,1310000),d12.Controller(),d11,args.out or Path(tmp),args.record)
