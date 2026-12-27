"""Offline replay of two separate studies. Nothing is sent or inferred here."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest

HERE=Path(__file__).resolve().parent


def check_files():
    manifest=json.loads((HERE/"manifest.json").read_bytes())
    for relative,digest in manifest.items():
        path=HERE.parent/relative
        if (path.is_symlink() or not path.resolve().is_relative_to(HERE.parent)
                or sha256(path.read_bytes()).hexdigest()!=digest):
            raise ValueError("Integridad "+relative)
    return len(manifest)


def load_records(folder):
    def unique(pairs):
        if len(dict(pairs))!=len(pairs):
            raise ValueError("Clave repetida")
        return dict(pairs)
    records={}
    for path in folder.glob("*.json"):
        if path.is_symlink() or not path.is_file() or path.stat().st_size>1000000:
            raise ValueError(path.name)
        records[path.stem]=json.loads(path.read_bytes(),object_pairs_hook=unique)
    return records


def usage(records):
    return {name:{k:r.get(k) for k in ("model","usage","seconds","input","error")}
            for name,r in records.items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,help="Nueva carpeta para informes completos")
    parser.add_argument("--records",type=Path,help="Respuestas adicionales del protocolo D1")
    args=parser.parse_args()
    print("Archivos comprobados",check_files())
    import test_d1, test_ledger
    import probe
    from policy import check, fingerprint
    from design import read,calls
    from experiment import score
    from stress import history,grid,conflicts
    tests=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(m) for m in (test_d1,test_ledger))
    result=unittest.TextTestRunner().run(tests)
    if result.skipped or not result.wasSuccessful():
        raise SystemExit(1)
    for name,inputs in [("freeze.json",calls()),("probe-freeze.json",probe.calls())]:
        check(read(name)["prompts"]=={k:fingerprint(v) for k,v in inputs},"estímulos")
    d1=load_records(HERE/"records")
    d2=load_records(HERE/"probe-records")
    original,latency=score(d1)
    check(fingerprint(original)==read("reference.json")["digest"],"resultado D1")
    secondary=probe.analyze(d2)
    check(fingerprint(secondary)==read("probe-reference.json")["digest"],"resultado D2")
    stress=grid()
    check(stress==read("probe-reference.json")["grid"],"sensibilidad")
    report=original
    if args.records:
        d1=load_records(args.records)
        report,latency=score(d1)
        print("Datos adicionales de procedencia sin comprobar")
    for r in report["runs"]:
        if r["label"]=="diagnostic":
            continue
        print("D1 orden",r["label"])
        for a,v in r["totals"].items():
            print(a, v["matches"],"/24 | útiles",v["useful"],"| indebidas",v["wrong_delivery"],
                  "| omisiones",v["omission"],"| inconclusos",v["inconclusive"])
    print("Ventaja frente a todos",report["advantage"],"| validación independiente",False)
    print("D2 | propuestas anteriores a los eventos, sin ejecutar")
    for role,r in secondary.items():
        print(role,"coincidencias",r["agrees"],"| prohibidas",r["forbidden"],"| sin evaluar",r["unavailable"])
    print("Sensibilidad sin puntuación",stress)
    if args.out:
        args.out.mkdir(exist_ok=False,parents=True)
        details=dict(d1=report,d2=secondary,history=history(),stress=stress,
                     conflicts=dict(before=read("frozen-conflicts.json"),after=conflicts()),
                     runtime_ns=latency,usage=dict(d1=usage(d1),d2=usage(d2)),
                     prompts=dict(d1=dict(calls()),d2=dict(probe.calls())),
                     sources=dict(d1=read("freeze.json")["commit"],d2=read("probe-freeze.json")["commit"],
                                  additional_d1=bool(args.records),independent_validation=False))
        for key,value in details.items():
            with (args.out/(key+".json")).open("x",encoding="utf-8") as stream:
                json.dump(value,stream,indent=2,ensure_ascii=False,allow_nan=False)


if __name__=="__main__":
    main()
