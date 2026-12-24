# Quickstart / Primera ejecución

Para empezar una corrida nueva, usá la [descarga vigente / current download](https://arquia.live/ARQUIA/eval-001/descargar.php). For automated downloads, resolve `current.evaluator` in the [live JSON index](https://raw.githubusercontent.com/argensite/arquia-eval-001/main/evaluacion/index.json) for each run. Record the resolved commit with your results.

**¿Qué versión descargué?** Consultá el archivo `VERSION` en la raíz del ZIP. En la v0.2.10, el índice incluido conserva la 0.2.9 como base de comparación. Para una corrida nueva, consultá el índice en línea enlazado arriba.

**Which version did I download?** Read `VERSION` at the top of the extracted folder. The index bundled with v0.2.10 records 0.2.9 as the comparison baseline. Use the live index above for a new run.

## Descarga vigente · Current download

**ARQUÍA-EVAL-001 v0.2.10 · revisión / revision `906cf2de1556`** · [Descargar código ZIP / Download source ZIP](https://github.com/argensite/arquia-eval-001/archive/906cf2de1556c9cd55b661f84e9be89a98285232.zip) · [Manifiesto SHA-256 / SHA-256 manifest](https://github.com/argensite/arquia-eval-001/blob/906cf2de1556c9cd55b661f84e9be89a98285232/CHECKSUMS.sha256)

Descomprimí el ZIP y ejecutá `python3 verify_package.py` para comprobar sus archivos. Los cambios de esta edición están en `RELEASE_NOTES.md`.

Extract the ZIP and run `python3 verify_package.py` to check the files. See `RELEASE_NOTES.md` for the changes in this edition. Python 3.10+.

Para repetir la corrida, guardá el commit completo del ZIP o de tu copia de Git. Citá la guía por separado. Record the full ZIP or checkout commit with your results. Cite the guide separately.

## Ejemplo / Example

[Compará dos registros / Compare paired lookup records](RELEASE_NOTES.md). Si se pierde el primer evento, el segundo conserva su posición. Dos registros pueden compartir la misma pérdida. A separate reference can expose losses that affect both recorders. The ordinary score is unchanged.

[Ejecutá los casos D a I / Run cases D through I](RELEASE_NOTES.md). [Historial para reproducir informes anteriores / History for earlier runs](evaluacion/MATERIALES.md#versiones-históricas-de-la-batería--historical-suite-versions).

## Linux and macOS

```sh
python3 verify_package.py
python3 runner.py --evaluator YOUR_NAME --relationship unspecified > historical.json
python3 community_runner.py --markdown community.md > community.json
python3 community_runner.py --example-jsonl > example.json
python3 verify_report.py historical.json --cases cases.json
python3 verify_report.py community.json --cases suites/community-v1.json
python3 render_report.py historical.json --output historical.md
python3 check_all.py --output checks
python3 -m unittest -v experiments.custody_pilot.test_pilot experiments.observed_effect.test_observation
```

## Windows PowerShell

```powershell
py -3 verify_package.py
py -3 runner.py --evaluator YOUR_NAME --relationship unspecified | Out-File -Encoding utf8 historical.json
py -3 community_runner.py --markdown community.md | Out-File -Encoding utf8 community.json
py -3 community_runner.py --example-jsonl | Out-File -Encoding utf8 example.json
py -3 verify_report.py historical.json --cases cases.json
py -3 verify_report.py community.json --cases suites/community-v1.json
py -3 render_report.py historical.json --output historical.md
py -3 check_all.py --output checks
py -3 -m unittest -v experiments.custody_pilot.test_pilot experiments.observed_effect.test_observation
```

Report readers accept UTF-8 with or without BOM. Avoid UTF-16 redirection in older
PowerShell. `check_all.py` captures child bytes directly and creates complete
stdout/stderr/exit receipts, independent of shell redirection.

Reference commands return 0. Historical reference: 29/29; community: 34/34.
A failing candidate returns 1. Invalid invocation/isolation unavailable returns
nonzero; no run is inferred. To see a deliberate fault:

```sh
python3 runner.py --negative-control receipt-renewal > negative.json
```

Expected exit is **1**, 14/29 historical cases match. All five controls are checked
by `check_all.py`; do not invert every nonzero exit into a successful detection.

## Own cases and package

```sh
python3 generate_cases.py --seed 42 --count 32 --output generated.json
python3 community_runner.py --cases generated.json > generated-result.json
python3 build_release.py --output dist
```

Use a fresh output filename for generated cases. The builder uses an explicit
inventory and never sweeps untracked files or regenerates historical reports.
Two builds from the same source identity must have identical ZIP bytes. Runtime
measurements contain timestamps and duration and are compared semantically.

Optional external execution on Linux needs existing `bwrap`, `findmnt`, a systemd user manager and delegated cgroup v2:

```sh
python3 community_runner.py --candidate-dir examples --accept-external-code > isolated.json
python3 strict_unittest.py isolation_checks resource_checks
```

For this host's isolation checks, TMPDIR must point to persistent disk, not tmpfs.
No dependencies are installed automatically. See ADAPTER and SECURITY for the
boundary actually enforced and the limits. Windows/macOS can run the reference
and shipped example; arbitrary external code is refused there by this launcher.
