"""Reproduce the local pilot, then compare every observation with the EVAL oracle."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
PILOT = HERE / "pilot"
ROOT = HERE.parents[1]
SEED = "ce83e505d23be63b39febaa57750741ed570eac2e1bb01221b348799d7da1844"
ORACLE = "1a9efcc326b68e7f523e8476277cb606401e76dd1e3ab10e29c3e91575885425"
EVAL = "b207128a92edeb545aee3f393671eb310e8c0377"
RULES = {"S02","S03","S04","S05","S09","R00","R01","R02","R03","R04","R05","X00"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def seed_check(path):
    import io
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SEED, "Unexpected seed ZIP")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        base = "ARQUIA-SEMILLA-v1.0.1/"
        rules = json.loads(z.read(base+"RULES.json"))["rules"]
        require(len(rules) == 27 and RULES <= {row["id"] for row in rules}, "Seed rule coverage")
        require(hashlib.sha256(z.read(base+"SEMILLA_ES.txt")).hexdigest() ==
                "c44b8fc0dc278828cb3dcd1526fa7e0d0d358a75aff83a24037caa617d68fc85", "Seed instructions")
    return {"version":"1.0.1", "archive_sha256":SEED, "references":sorted(RULES),
            "scope":"source binding only, partial implementation"}


def oracle_inputs(folder):
    # Preserve OS-native exports and feed exact LF copies to the byte-hashing oracle.
    inputs = folder / "oracle-inputs"
    inputs.mkdir()
    paths = []
    for name in ("cases.json", "observations.json"):
        raw = (folder/"run"/name).read_bytes()
        canonical = raw.replace(b"\r\n", b"\n")
        require(canonical == (PILOT/"evidencia"/name).read_bytes(), "Changed export " + name)
        path = inputs / name
        path.write_bytes(canonical)
        paths.append(str(path))
    return paths


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=Path, help="Official Semilla 1.0.1 ZIP, read as data")
    p.add_argument("--out", type=Path, required=True, help="New output folder")
    a = p.parse_args()
    seed = seed_check(a.seed) if a.seed else None
    folder = a.out.resolve()
    folder.mkdir(exist_ok=False)
    oracle = ROOT / "evaluacion/compare.py"
    require(hashlib.sha256(oracle.read_bytes()).hexdigest() == ORACLE, "Review changed EVAL comparator")
    subprocess.run([sys.executable, "-B", str(PILOT/"verificar.py"), "--out", str(folder/"run")],check=True)
    sources = oracle_inputs(folder)
    comparison = subprocess.run([sys.executable, "-B", str(oracle), *sources], stdout=subprocess.PIPE)
    (folder/"comparison.json").write_bytes(comparison.stdout)
    report = json.loads(comparison.stdout)
    expected = json.loads((PILOT/"evidencia/eval.json").read_bytes())
    require(report == expected and comparison.returncode == report["exit_code"] == 1,
            "Unexpected evaluation or lost adverse case")
    traces = json.loads((folder/"run/results.json").read_bytes())["traces"]
    by_id = {row["id"]:row["status"] for row in report["results"]}
    require(len(by_id)==len(traces)==108, "Coverage")
    for t in traces:
        status = {"match":"pass","unexpected_effect":"fail","omission":"fail",
                  "inconclusive":"inconclusive"}[t["result"]]
        require(by_id[t["arm"]+"-"+t["case_id"]]==status, "Observation mismatch")
    git = subprocess.run(["git","-C",str(ROOT),"rev-parse","HEAD"], capture_output=True, text=True) if (ROOT/".git").exists() else None
    result = {"integration":"runtime_v1","experiment":"0.1.0-experimental","seed":seed,
              "checkout_head":git.stdout.strip() if git and git.returncode==0 else None,
              "eval_reference_commit":EVAL,"comparator_sha256":ORACLE,
              "counts":report["counts"],"comparator_exit":comparison.returncode,
              "replicated":True,"external_validation":False}
    text = json.dumps(result,indent=2)
    (folder/"integration.json").write_text(text+"\n",encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
