"""Verify the two frozen planning studies and separate hindsight witnesses."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def check(path, reference):
    actual = json.loads(path.read_bytes())
    if actual != json.loads((ROOT / reference).read_bytes()):
        raise ValueError(f"Reproduction failed for {reference}")
    return actual


def replay(out):
    def run(*args):
        subprocess.run([sys.executable, "-B", *args], cwd=ROOT, check=True)

    run("-m", "unittest", "test_study", "test_replan", "test_offline")
    for series in ("D6", "D7"):
        folder = out / series
        run("replan.py", series, str(folder))
        summary = check(folder / "summary.json", series + ".json")
        for arm in ("candidate_plan", "reinforced_plan"):
            totals = [row["totals"][arm] for row in summary["families"].values()]
            print(series, arm, {k: sum(t[k] for t in totals) for k in
                  ("arrived", "served", "worst", "total", "critical", "peak_staff")}, flush=True)
    run("offline.py", str(out / "D6"))
    check(out / "D6" / "offline.json", "D6-offline.json")
    print("D6 and D7 reproduced. Internal simulation only. No general advantage established.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory for traces and timings")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        replay(args.out.resolve())
    else:
        with TemporaryDirectory() as tmp:
            replay(Path(tmp))
