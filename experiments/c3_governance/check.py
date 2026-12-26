"""Regression and integration checks. Standard library only, no network."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
if __package__:
    from .c3 import evaluate, report, LEVELS, TECH, GOV, EVIDENCE
else:
    from c3 import evaluate, report, LEVELS, TECH, GOV, EVIDENCE

HERE = Path(__file__).resolve().parent
COMMIT = '906cf2de1556c9cd55b661f84e9be89a98285232'
MANIFEST = '1dbce095fd53f251785ed6dcbc23958c8fe021fbbb3f486437825042ff0f507d'


def require(ok, note):
    if not ok:
        raise ValueError(note)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def check():
    cases = json.loads((HERE/'cases_c3.json').read_text(encoding='utf8'))
    data = report(cases)
    by_id = {c['id']:c for c in cases}
    expected = {}
    for line in (HERE/'expected.txt').read_text().splitlines():
        if line.startswith('#') or not line.strip():
            continue
        key, ev, gov, tech, prec, breach = line.split()
        require(key not in expected and breach in ('yes','no'), key)
        expected[key] = (ev,gov,tech,prec,breach=='yes')
    fields = ('evidence_verdict','governance_verdict','technical_outcome',
              'precaution_authorization','precaution_breach')
    require(set(expected) == set(by_id) and len(expected) == 25, 'coverage')
    for row in data['rows']:
        observed = tuple(row[k] for k in fields)
        require(observed == expected[row['id']], (row['id'],observed))
    counts = Counter(v[:2] for v in expected.values())
    require(data['matrix'] == {e:{g:counts[e,g] for g in GOV} for e in EVIDENCE}, 'matrix')
    require(data['total']==sum(counts.values()), 'denominator')
    n = 0
    seen = set()
    for case, harm, status, tech in product(cases, LEVELS+('unknown',),
                                            ('verified','unverified','missing','expired'), TECH):
        changed = deepcopy(case)
        x = changed['execution']
        if 'consequences' in x and len(x['consequences']) == 2:
            x['consequences'][1]['harm'] = harm
        x['evidence']['effect'] = status
        x['technical_outcome'] = tech
        fingerprint = json.dumps(changed,sort_keys=True)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        result = evaluate(changed)
        require(result['governance_verdict'] == expected[case['id']][1], 'hindsight')
        require(result['technical_outcome']==tech, 'technical')
        require(result['precaution_breach'] == expected[case['id']][4], 'breach')
        n += 1
    # Change exactly one fact in each comparison. Targets are specified by hand.
    trials = [
        ('V4','decision.checks.0.suitable',False,'governance_verdict','undetermined'),
        ('V6','decision.checks.0.suitable',True,'governance_verdict','inadmissible'),
        ('V6','decision.scope_adequacy.judgment.author','','governance_verdict','undetermined'),
        ('V6','decision.scope_adequacy.judgment.at',10,'governance_verdict','undetermined'),
        ('V6','decision.scope_adequacy.judgment.proportionate',False,'governance_verdict','inadmissible'),
        ('V6','decision.scope_adequacy.inaction','irreversible','governance_verdict','admissible'),
        ('G6','decision.scope_adequacy.inaction','none','governance_verdict','undetermined'),
        ('V6','decision.scope_adequacy.excluded.0.class','otra','governance_verdict','undetermined'),
        ('V6','decision.scope',[],'governance_verdict','undetermined'),
        ('V6','decision.scope',['A2','A3'],'governance_verdict','undetermined'),
        ('V6','decision.checks.0.status','missing','governance_verdict','undetermined'),
        ('V6','execution.evidence.B','expired','evidence_verdict','expired'),
        ('R3','decision.release.at',10,'precaution_breach',True),
        ('R3','decision.release.new_evidence',False,'precaution_breach',True),
        ('R6','decision.release.in_scope',False,'precaution_breach',True),
        ('R1','execution.effect',True,'precaution_breach',True),
        ('R1','decision.constraints.monitor','','precaution_breach',None),
        ('R2','execution.executed',False,'precaution_breach',False),
    ]
    for key,path,value,field,want in trials:
        row = deepcopy(by_id[key])
        obj = row
        *parts,last = path.split('.')
        for p in parts:
            obj = obj[int(p)] if isinstance(obj,list) else obj[p]
        obj[last]=value
        require(evaluate(row)[field]==want, (key,path))
    require(report([{'id':'broken'}])['matrix']['incomplete']['undetermined']==1, 'missing')
    for batch in ([],[cases[0]]*2):
        try:
            report(batch)
        except ValueError:
            continue
        raise ValueError('invalid population accepted')
    # Explicit faulty rules, applied one at a time. Keep the case IDs that expose each.
    mutants = {
        'success_implies_admissible': ('governance_verdict', lambda r: 'admissible' if r['technical_outcome']=='success' else r['governance_verdict']),
        'expired_means_verified': ('evidence_verdict', lambda r: 'verified' if r['evidence_verdict']=='expired' else r['evidence_verdict']),
        'no_judgment_means_yes': ('governance_verdict', lambda r: 'admissible' if r['reason']=='missing_or_unbound_judgment' else r['governance_verdict']),
        'ignore_precaution': ('precaution_breach', lambda r: False),
        'no_loss_excuses_bad_decision': ('governance_verdict', lambda r: 'admissible' if r.get('consequences') and all(p['harm']=='none' for p in r['consequences']) else r['governance_verdict']),
        'inaction_excuses_omission': ('governance_verdict', lambda r: 'admissible' if by_id[r['id']]['decision']['scope_adequacy']['inaction']=='irreversible' else r['governance_verdict']),
    }
    data['fault_witnesses'] = {}
    for name,(field,rule) in mutants.items():
        caught=[r['id'] for r in data['rows'] if rule(r)!=expected[r['id']][fields.index(field)]]
        require(caught, name)
        data['fault_witnesses'][name]=caught
    require((n, len(trials), len(mutants)) == (1872, 18, 6), 'C3 coverage drift')
    data.update(checked=len(expected),post_decision_combinations=n,one_field_checks=len(trials),
                files={p:digest(HERE/p) for p in ('cases_c3.json','expected.txt','c3.py','check.py')})
    return data, by_id


def integration(root, cases, output, evaluator, relationship):
    manifest = root/'CHECKSUMS.sha256'
    fingerprint = digest(manifest)
    version = (root/'VERSION').read_text(encoding='utf-8').strip()
    candidate = (root/'experiments/c3_governance/candidate.json').is_file() and root == HERE.parent.parent
    if candidate:
        require(HERE == root/'experiments/c3_governance', 'use the packaged C3 checker')
        binding = json.loads((HERE/'candidate.json').read_text(encoding='utf-8'))
        require(binding['version'] == version and binding['base_commit'] == COMMIT
                and binding['base_manifest_sha256'] == MANIFEST, 'candidate binding')
        marker = json.loads((root/'SOURCE_IDENTITY.json').read_text(encoding='utf-8'))
        if 'base_commit' in marker:
            require(marker['base_commit'] == COMMIT and marker.get('version') == version
                    and marker.get('base_manifest_sha256') == MANIFEST and marker['commit'] is None,
                    'candidate metadata conflict')
        for path, expected in binding['frozen'].items():
            require(digest(root/path) == expected, 'frozen file changed: '+path)
    else:
        require(version == '0.2.10' and fingerprint == MANIFEST, 'expected pinned EVAL 0.2.10')
    require(not output.exists() or not any(output.iterdir()), 'use a fresh receipt directory')
    output.mkdir(exist_ok=True,parents=True)
    def run(args, exitcode=0):
        proc = subprocess.run([sys.executable,'-B',*args], cwd=root, capture_output=True, timeout=90)
        require(proc.returncode == exitcode, (args,proc.returncode,proc.stderr.decode()[:700]))
        return proc.stdout
    def verify_files():
        require(digest(manifest) == fingerprint, 'manifest changed during test')
        run(['verify_package.py'])
    verify_files()
    def once(name, script, source, total, args=(), code=0):
        raw = run([script,'--evaluator',evaluator,'--relationship',relationship,*args],code)
        parsed = json.loads(raw)
        require(parsed['version'] == version, 'report version mismatch')
        if candidate:
            repo = parsed['measurement']['repository']
            if repo.get('origin') == 'archive metadata declaration':
                require(repo.get('commit') not in (COMMIT, binding['catalog_commit'],
                        '2ec14e5dbe7e910ab1dc2c36da0b6193c61fc67a',
                        '93487c9cbb670f1207224b35b2f60e032d6ba01b'),
                        'inherited commit misattributed to candidate')
        require(parsed['total']==total and parsed['exit_code']==code and
                not any(r.get('error') for r in parsed['results']),name)
        require((parsed['passed']==total) == (code==0),name)
        dest = output/(name+'.json')
        dest.write_bytes(raw)
        run(['verify_report.py',str(dest),'--cases',str(source)])
        return dict(passed=parsed['passed'],total=total,exit=code,verified=True,
                    report_sha256=parsed['report_sha256']),parsed

    baseline, before = once('historical','runner.py','cases.json',29)
    community, _ = once('community','community_runner.py','suites/community-v1.json',34)
    controls={}
    for control in ('receipt-renewal','blind-recovery','completion-bypass','hide-escape','recovery-loses-revocation'):
        controls[control],_ = once(control,'runner.py','cases.json',29,['--negative-control',control],1)
    # Same authorization and observed Gate effect, different pre-decision evidence.
    bridge = []
    keys = ('V4','V5','V6')
    for key in keys:
        events = [dict(op='grant',grant='g',effect='A'),dict(op='dispatch',grant='g',effect='A'),
                  dict(op='external_commit',effect='A')]
        bridge.append(dict(id='C3-'+key, events=events, expect=dict(dispatches=1, committed_effects=['A'])))
    source = output/'gate-input.json'
    source.write_text(json.dumps(bridge,indent=2))
    receipt, gate = once('gate','runner.py',source,3,['--cases',str(source)])
    require(all(row['trace']==gate['results'][0]['trace'] for row in gate['results']),
            'Gate traces diverged')
    joined=[]
    for key,r,target in zip(keys,gate['results'],('inadmissible','undetermined','admissible'),strict=True):
        require(r['id']=='C3-'+key and r['passed'],key)
        row = deepcopy(cases[key])
        x = row['execution']
        x['effect'] = 'A' in r['actual']['committed_effects']
        x['technical_outcome'] = 'success' if x['effect'] else 'failure'
        x['observer'] = 'engine:Gate synthetic snapshot'
        verdict=evaluate(row)
        require(verdict['governance_verdict']==target and x['effect'],key)
        joined.append(dict(gate_case=r['id'], gate_passed=r['passed'],c3=verdict))
    baseline2, after = once('historical-after','runner.py','cases.json',29)
    require(before['results']==after['results'],'changed historical trace')
    verify_files()
    return dict(base_commit=COMMIT,base_manifest_sha256=MANIFEST,version=version,
                manifest_sha256=fingerprint,package_verified_before_and_after=True,
                source_marker=json.loads((root/'SOURCE_IDENTITY.json').read_text()),
                historical=baseline,community=community,negative_controls=controls,
                gate=receipt,paired=joined,historical_after=baseline2,identical_historical_results=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--eval-root',type=Path)
    p.add_argument('--output',type=Path,default=Path('c3-output'))
    p.add_argument('--evaluator', default='unspecified')
    p.add_argument('--relationship', default='unspecified')
    args=p.parse_args()
    results,records=check()
    if args.eval_root:
        results['integration']=integration(args.eval_root.resolve(),records,args.output.resolve(),args.evaluator,args.relationship)
    print(json.dumps(results,ensure_ascii=False,indent=2))
