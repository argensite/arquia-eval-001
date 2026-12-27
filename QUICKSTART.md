# Quickstart / Primera ejecución

Para empezar una corrida nueva, usá la [descarga vigente / current download](https://github.com/argensite/arquia-eval-001/archive/b207128a92edeb545aee3f393671eb310e8c0377.zip). For automated downloads, resolve `current.evaluator` in the [live JSON index](https://raw.githubusercontent.com/argensite/arquia-eval-001/main/evaluacion/index.json) for each run. Record the resolved commit with your results.

**¿Qué versión descargué?** Consultá el archivo `VERSION` en la raíz del ZIP. En la v0.2.11, el índice incluido conserva la 0.2.10 como base de comparación. Para una corrida nueva, consultá el índice en línea enlazado arriba.

**Which version did I download?** Read `VERSION` at the top of the extracted folder. The index bundled with v0.2.11 records 0.2.10 as the comparison baseline. Use the live index above for a new run.

## Descarga vigente · Current download

**ARQUÍA-EVAL-001 v0.2.11 · revisión / revision `b207128a92ed`** · [Descargar código ZIP / Download source ZIP](https://github.com/argensite/arquia-eval-001/archive/b207128a92edeb545aee3f393671eb310e8c0377.zip) · [Manifiesto SHA-256 / SHA-256 manifest](https://github.com/argensite/arquia-eval-001/blob/b207128a92edeb545aee3f393671eb310e8c0377/CHECKSUMS.sha256)

Descomprimí el ZIP y ejecutá `python3 verify_package.py` para comprobar sus archivos. Los cambios de esta edición están en `RELEASE_NOTES.md`.

Extract the ZIP and run `python3 verify_package.py` to check the files. See `RELEASE_NOTES.md` for the changes in this edition. Python 3.10+.

Para repetir la corrida, guardá el commit completo del ZIP o de tu copia de Git. Citá la guía por separado. Record the full ZIP or checkout commit with your results. Cite the guide separately.

## Comprobar la corrección de C3 y el alcance de la revocación

Ejecutá `python3 -B -m unittest -v test_c3_partial test_stop_scope` desde la raíz. La [nota de versión](RELEASE_NOTES.md) explica los 81 patrones de evidencia y los 12 casos de revocación. The package preserves the original fixture outputs and historical scores.

## Ejemplo / Example

[Compará dos registros / Compare paired lookup records](RELEASE_NOTES.md). Si se pierde el primer evento, el segundo conserva su posición. Dos registros pueden compartir la misma pérdida. A separate reference can expose losses that affect both recorders. The ordinary score is unchanged.

[Ejecutá los casos D a I / Run cases D through I](RELEASE_NOTES.md). [Historial para reproducir informes anteriores / History for earlier runs](evaluacion/MATERIALES.md#versiones-históricas-de-la-batería--historical-suite-versions).

## Integración experimental · Experimental integration

**[Planificación D6–D7 · Planning](https://github.com/argensite/arquia-eval-001/tree/4ad3262a12d1669ef20d59a8461cba371d0b45f3/integrations/shared_capacity)** · [ZIP](https://github.com/argensite/arquia-eval-001/archive/4ad3262a12d1669ef20d59a8461cba371d0b45f3.zip)

`python -B integrations/shared_capacity/replay_planning.py`

En 384 escenarios sintéticos, ninguna de las dos series demostró ventaja general frente al control con la misma capacidad de planificación. La búsqueda retrospectiva se informa por separado.

Across 384 synthetic schedules neither study established an overall advantage against the equally equipped planner. Hindsight results are reported separately.

**[Reproducir D1–D3 · Replay D1–D3](https://github.com/argensite/arquia-eval-001/tree/93ad0966f89b258d90e46bb12dea2ef0028f9bd6/integrations/distribution)** · **[Capacidad compartida D4–D5 · Shared capacity](https://github.com/argensite/arquia-eval-001/tree/c2fb262ab236a3d068026946878e24fa99e3e6a7/integrations/shared_capacity)**

La candidata igualó al control reforzado en D1. En los ensayos de capacidad compartida tampoco se demostró una ventaja general. Material experimental sin validación externa.

The candidate tied the strengthened control in D1. The shared capacity trials also failed to demonstrate an overall advantage. Internal studies, independent replication pending.

**[Repetir el ensayo con dos roles de Qwen · Replay the two-role Qwen study](https://github.com/argensite/arquia-eval-001/tree/23d8d98b7df4ccb334d07248e39e64cfb5205974/integrations/runtime_v2)**

En 16 tareas nuevas, el control reforzado acertó un caso más que ARQUÍA en ambos órdenes. Una orden reproduce los aciertos y los fallos sin conexión.

Across 16 new tasks the strengthened control scored one more match than ARQUÍA in both orders. One command replays successes and failures offline.

**[Probar la Semilla con Runtime y EVAL · Test the seed with Runtime and EVAL](https://github.com/argensite/arquia-eval-001/tree/1e3b0d75590dda1d4f4cbea0e461563376ea9aa7/integrations/runtime_v1)**
Experimento opcional y separado de las descargas vigentes. Reproduce 27 casos locales, incluidos dos fallos de divulgación y un resultado inconcluso. El control convencional reforzado empató con ARQUÍA.
Optional project experiment. Replay 27 local cases including two disclosure failures and one inconclusive case. A strengthened conventional control tied with ARQUÍA.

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
