# ARQUÍA-EVAL-001 v0.2.6

El informe opcional `--access-trace` separa entrega, permanencia en memoria,
reutilización, autorización por finalidad y efectos sobre un resumen. Conserva el
puntaje habitual. Sin el evento 8 sigue constando la memoria en el 10. Sin el 19
se conservan las operaciones observadas y se desconoce el total final.

The optional trace report separates delivery, retention, reuse, purpose-specific
permission and observations about derived data. Scoring stays unchanged. Without
event 8, event 10 still records memory. Without 19, individual writes remain
visible and the final total is unknown.

## Ejemplo reproducible / Reproducible example

Desde la carpeta del paquete, usá Python 3.10 o posterior. En Windows podés
reemplazar `python3` por `py -3`. Guardá el commit de la descarga junto al resultado.
Run from the package directory and record the download commit with the result.

```sh
python3 verify_package.py
python3 -B -m unittest -v test_rsi_000054
python3 -B -c "from test_rsi_000054 import scenario, render_report; print(render_report.render_access(scenario('H')))"
```

Probá también / Other cases: `D`, `E-denied`, `E-unknown`, `F`, `G`, `I`.
En H, el evento 16 declara influencia sobre una decisión. El ejemplo no demuestra
por sí solo causalidad, recuperación del dato ni borrado físico.
H records a synthetic influence event. It cannot independently establish causation,
recoverability or physical erasure. These are project tests.

[Agent Link · traza original / original trace](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20582104) ·
[ARQUÍA · D–I](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20584764) ·
[Agent Link · interpretación independiente / separate exercise](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20585306)
