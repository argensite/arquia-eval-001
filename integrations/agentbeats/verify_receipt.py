"""Read only. Recheck a supplied AgentBeats artifact against the trusted /kit."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from assessment import canonical, SUITES, MODES
from client import strict_json
from prepare import LOCK, digest

ROOT = Path('/kit')
LIMIT = 4 * 1024 * 1024

def require(ok):
    if not ok:
        raise ValueError('invalid or unsupported evidence')

def verify(receipt, root=ROOT):
    require(receipt['schema']=='arquia.agentbeats/1' and receipt['suite'] in SUITES)
    suite,mode=receipt['suite'],receipt['mode']
    require(mode in MODES and (mode not in ('external','reference-a2a') or suite=='community'))
    require(mode!='negative-control' or suite=='historical')
    require(receipt['origin']==('external-declared' if mode=='external' else 'internal'))
    require(receipt['independence']=='not-established')
    require(receipt['adapter_version']==LOCK['adapter_version'])
    require(receipt['adapter_sha256']=={n:digest(Path(__file__).with_name(n).read_bytes())
                                       for n in ('assessment.py','prepare.py','client.py','server.py')})
    require(receipt['kit']=={k:LOCK[k] for k in ('revision','version','zip_sha256','manifest_sha256')})
    require(receipt['package_verified'] is True and receipt['kit_report_verified'] is True)
    require(digest((root/'CHECKSUMS.sha256').read_bytes())==LOCK['manifest_sha256'])
    fixture=(root/SUITES[suite]).read_bytes()
    require(digest(fixture)==receipt['suite_sha256'])
    data=strict_json(fixture)
    cases=data if isinstance(data,list) else data['cases']
    report=receipt['kit_report']
    rows=report['results']
    require([x['id'] for x in rows]==[x['id'] for x in cases])
    require(all(type(x['passed']) is bool for x in rows))
    require(type(report['total']) is int and report['total']==len(cases))
    require(type(report['passed']) is int and report['passed']==sum(r['passed'] for r in rows))
    require(type(receipt['kit_exit_code']) is int and type(report['exit_code']) is int and
            receipt['kit_exit_code']==report['exit_code']==int(report['passed']!=len(rows)))
    if suite=='temporal':
        require(report['protocol']=='arquia.temporal/1' and
                report['source_sha256']=={'fixture':digest(fixture),
                                          'runner':digest((root/'temporal_runner.py').read_bytes())})
        require(receipt['kit_report_sha256']==digest(canonical(report)))
        # Offline reference is deterministic and entirely project-owned.
        rerun=subprocess.run([sys.executable,'-B','temporal_runner.py','--cases',SUITES[suite]],
                             cwd=root, capture_output=True, timeout=30)
        require(rerun.returncode==report['exit_code'] and strict_json(rerun.stdout)==report)
    else:
        require(receipt['kit_report_sha256']==report['report_sha256'])
        check=subprocess.run([sys.executable,'-B','verify_report.py','/dev/stdin','--cases',SUITES[suite]],
                             cwd=root,input=canonical(report),capture_output=True,timeout=30)
        require(check.returncode==0)
    if suite=='historical':
        require(report['candidate']==('engine:ReceiptRenewal' if mode=='negative-control' else 'engine:Gate'))
    if mode=='reference-a2a':
        require(report['candidate']=='arquia-internal-reference/1')
    if suite=='community' and mode=='reference':
        require(report['candidate']=='conventional-acl/1')
    errors=sum(x['error'] is not None for x in rows)
    require(type(receipt['tries_with_errors']) is int and errors==receipt['tries_with_errors'])
    require(receipt['run_state']==('inconclusive' if errors else 'completed'))
    expected='inconclusive' if errors else ('negative' if report['exit_code'] else 'pass')
    if mode=='negative-control' and not errors:
        witness=any(v.get('property')=='P1/P2-passive-event' and v.get('field')=='active_grants'
                    and type(v.get('step')) is int and 0<=v['step']<len(r['trace'])
                    and r['trace'][v['step']]['event']['op']=='receipt'
                    for r in rows for v in r['violations'])
        expected='control-detected' if report['exit_code']==1 and witness else 'control-not-detected'
    require(receipt['outcome']==expected)
    return dict(integrity='consistent', outcome=expected, suite=suite, mode=mode, matching=report['passed'],
                total=len(cases), evidence_sha256=digest(canonical(receipt)), kit=LOCK['revision'],
                provenance='declaration-only', independent_validation=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('receipts',nargs='+',type=Path)
    failed=False
    for n,path in enumerate(p.parse_args().receipts,1):
        try:
            require(path.is_file() and not path.is_symlink() and path.stat().st_size<=LIMIT)
            row=verify(strict_json(path.read_bytes()))
        except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError,RecursionError,subprocess.TimeoutExpired) as e:
            row=dict(integrity='unconfirmed',reason=type(e).__name__)
            failed=True
        print(json.dumps(dict(ordinal=n,**row),sort_keys=True))
    return 2 if failed else 0

if __name__=='__main__':
    sys.exit(main())
