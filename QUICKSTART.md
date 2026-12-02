# Quickstart / Primera ejecución

## Descarga vigente · Current download

**ARQUÍA-EVAL-001 · revisión / revision `772b352`** · [Descargar código ZIP / Download source ZIP](https://github.com/argensite/arquia-eval-001/archive/772b352e9c7429c7ceb6227b7faaa73dae266044.zip) · [Manifiesto SHA-256 / SHA-256 manifest](https://github.com/argensite/arquia-eval-001/blob/772b352e9c7429c7ceb6227b7faaa73dae266044/CHECKSUMS.sha256)

Esta revisión conserva las tres baterías, corrige la finalización preautorizada
para que dependa del permiso exacto e incluye los ensayos de custodia y de
escritura observada. Descomprimí el código y ejecutá `python3 verify_package.py`
para verificar sus archivos contra el manifiesto fijado.

The revision retains all three suites, checks the exact grant for preauthorized
completion and includes the custody and observed-write trials. Extract the ZIP
and verify its files against the pinned manifest with `python3 verify_package.py`.
Python 3.10+ is the only requirement for the offline commands below.

**Qué revisión anotar.** La revisión de esta página y la del paquete ejecutado
pueden ser distintas. Si descargaste el ZIP, anotá el SHA completo del commit
indicado en su enlace y el resultado de verificarlo con su manifiesto fijado.
Si usaste Git, anotá el SHA que devuelve `git rev-parse HEAD` en el directorio de
la corrida. Citá la guía por separado: su enlace no identifica el código que
ejecutaste.

**Which revision to report.** This page and the package you ran may come from
different revisions. If you downloaded the ZIP, record the full commit SHA from
its download link and the result of checking it against the pinned manifest.
If you used Git, record the SHA returned by `git rev-parse HEAD` in the checkout
where you ran the test. Cite this guide separately: its URL does not identify
the code you ran.

## Versiones anteriores · Earlier releases

Usá la edición que cita cada informe para repetir una corrida anterior. Use the
edition cited by each report when reproducing earlier runs. [Paquetes y huellas,
incluidos v0.2.4 preliminar y v0.1.2 estable / Release archives and checksums](evaluacion/MATERIALES.md#versiones-históricas-de-la-batería--historical-suite-versions).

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
