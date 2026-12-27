"""Replay recorded D4/D5 designs with a separate state observer."""
import argparse
import json
from pathlib import Path
import unittest
from study import study, require, ARMS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="New directory for traces, results and decision times")
    args=parser.parse_args()
    import test_study
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromModule(test_study))
    require(result.wasSuccessful() and not result.skipped,"guard tests failed")
    if args.out:
        args.out.mkdir(exist_ok=False,parents=True)
    for series in ("D4","D5"):
        report,rows,times=study(mixed=series=="D5")
        expected=json.loads(Path(__file__).with_name(series+".json").read_bytes())
        require(expected==report,"reproduction failed "+series)
        print(series,"trajectories",len(rows),"advantage",report["advantage"])
        for arm in ARMS:
            totals={k:sum(f["totals"][arm][k] for f in report["summary"].values())
                    for k in ("arrived","served","worst","total","critical","peak_staff")}
            print(arm,totals)
        print("different schedules", [r["seed"] for r in rows
              if r["arms"]["candidate"]["actions"]!=r["arms"]["reinforced"]["actions"]])
        if args.out:
            for key,body in [("summary",report),("traces",rows),("decision_ns",times)]:
                with (args.out/(series+"-"+key+".json")).open("x") as stream:
                    json.dump(body,stream,sort_keys=True,indent=2)


if __name__=="__main__":
    main()
