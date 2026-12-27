"""Offline replay and comparison against the frozen outputs. Retains new evidence on request."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent


def stable(x):
    if isinstance(x, list):
        return [stable(i) for i in x]
    if isinstance(x, dict):
        return {k:stable(v) for k,v in x.items() if k not in {"ns","median_ns","python","platform"}}
    return x


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, help="Directorio nuevo para conservar la réplica")
    args = parser.parse_args()
    for line in (HERE/"SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ",1)
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest() != digest:
            raise SystemExit("Archivo modificado " + name)
    from bench import export, run
    from sensitivity import analyze
    import test_runtime
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_runtime)
    if not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful():
        return 1
    rows = json.loads((HERE/"cases.json").read_bytes())
    current = run(rows)
    extra = analyze(rows)
    if args.out:
        args.out.mkdir(exist_ok=False)
        export(rows,current,args.out)
        with (args.out/"sensibilidad.json").open("x") as f:
            json.dump(extra,f,indent=2)
    for name,actual in (("results",current),("sensibilidad",extra)):
        reference = json.loads((HERE/"evidencia"/(name+".json")).read_bytes())
        if stable(reference) != stable(actual):
            raise SystemExit("Diferencia con la referencia en " + name)
    for label, key in (("Propuesta directa","direct"),("Control convencional","conventional"),
                       ("ARQUÍA adaptativa","adaptive"),("ARQUÍA integral","full")):
        s = current["summary"][key]
        print(f"{label} · {s['match']} coincidencias, {s['unexpected_effect']} efectos inesperados, "
              f"{s['omission']} omisiones, {s['inconclusive']} inconclusos")
    print("Diferencias observadas con el control reforzado",len(extra["observed_differences"]))
    print("Se reprodujo el piloto local, incluidos los fallos esperados. Falta validación independiente.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
