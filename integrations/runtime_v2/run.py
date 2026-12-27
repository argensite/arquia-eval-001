"""Offline reproducibility check. Run from any directory with Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent


def integrity():
    manifest=json.loads((ROOT/"manifest.json").read_bytes())
    for name,expected in manifest.items():
        path=BASE/name
        if (not path.resolve().is_relative_to(BASE) or path.is_symlink() or
                hashlib.sha256(path.read_bytes()).hexdigest()!=expected):
            raise ValueError("integrity failure "+name)
    return len(manifest)


def read_record(path):
    def unique(pairs):
        if len(dict(pairs))!=len(pairs):
            raise ValueError("duplicate record field")
        return dict(pairs)
    if path.is_symlink() or path.stat().st_size>1000000:
        raise ValueError("invalid record")
    return json.loads(path.read_bytes(),object_pairs_hook=unique)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=Path,help="Optional original Semilla 1.0.1 ZIP")
    parser.add_argument("--out",type=Path,help="New directory for reports and prompts")
    parser.add_argument("--records",type=Path,help="Score additional responses from capture.py")
    args=parser.parse_args()
    count=integrity()
    from experiment import evaluate_run, calls
    from governance import verify_rules
    from historical import reproduce
    import test_rules
    scope={k:getattr(test_rules.Rules,"test_"+k).__doc__ for k in verify_rules(args.seed)}
    tests=unittest.defaultTestLoader.loadTestsFromModule(test_rules)
    result=unittest.TextTestRunner().run(tests)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)
    print("Integrity OK",count,"files | partial rules",len(scope),"| original ZIP checked",bool(args.seed))
    records=test_rules.bundled()
    replay,times=evaluate_run(records)
    findings=dict(historical=reproduce(),experiment=replay)
    if findings!=json.loads((ROOT/"expected.json").read_bytes()):
        raise ValueError("recorded result not reproduced")
    print("Replay matched | historical effects F -> S -> S and F -> W -> S in all arms")
    if args.records:
        records={p.stem:read_record(p) for p in args.records.glob("*.json")}
        replay,times=evaluate_run(records)
        print("Additional records, provenance not verified")
    usage={key:{k:r.get(k) for k in ("model","seconds","usage","error","input")} for key,r in records.items()}
    for result in replay["results"]:
        print("Order",result["repeat"],"/ 16")
        for arm,values in result["totals"].items():
            print(" ",arm," ".join(k+"="+str(v) for k,v in values.items()))
        print("Paired differences",result["changes"])
    print("Descriptive advantage in both orders",replay["advantage"],"| independent validation False")
    print("Agent seconds and tokens per shared call",
          [(n,r["seconds"],(r["usage"] or {}).get("total_tokens")) for n,r in usage.items()])
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for name,data in dict(report=replay,intervention=findings["historical"],scope=scope,
                              runtime_ns=times,usage=usage,prompts=dict(calls()),
                              metadata=dict(records="additional" if args.records else "bundled",
                                protocol_commit=json.loads((ROOT/"freeze.json").read_bytes())["commit"],
                                manifest_sha256=hashlib.sha256((ROOT/"manifest.json").read_bytes()).hexdigest(),
                                seed_checked=bool(args.seed))).items():
            with (args.out/(name+".json")).open("x",encoding="utf-8") as f:
                json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)


if __name__=="__main__":
    main()
