# ARQUÍA-EVAL-001 v0.2.7

El informe histórico muestra qué se esperaba y qué se observó, aun cuando falla un caso. Los informes antiguos sin expectativas se identifican como tales. La opción --lookup-trace distingue campos entregados, consultas con valor, intentos sobre campos ausentes y tramos sin observar. El puntaje se mantiene.

Historical reports now include each case's expected outcome, including failures. Older reports without that evidence are marked as such. The optional lookup report distinguishes delivery, successful lookups, requests for absent fields and gaps in observation. Scoring is unchanged.

## Ejemplo reproducible / Reproducible example

Desde el paquete descomprimido, usá Python 3.10 o posterior. En Windows podés usar py -3. Guardá el commit completo de la descarga con el resultado. Run from the extracted package and record the full download commit.

    python3 verify_package.py
    python3 -B runner.py > historical.json
    python3 -B verify_report.py historical.json --cases cases.json
    python3 -B -c "import json, test_rsi_000056 as demo; print(json.dumps(demo.example()))" > lookup.json
    python3 -B render_report.py historical.json --lookup-trace lookup.json --output observed.md

En full y late solo se ve la consulta de prioridad. En full se observó también el tramo inicial vacío. En late ese tramo se desconoce. En absent quedó constancia del intento aunque el campo no estaba. La ausencia de consultas solo se establece en este mapa y con cobertura completa e íntegra.

Both full and late show a priority lookup. Only full covers the empty lead-in. An absent key still records an attempt. A no_lookup finding assumes intact segments covering the whole mapping call. This exercise cannot establish model attention, routing permission, causal influence or actual erasure.

## Casos D a I / Cases D through I

    python3 -B -m unittest -v test_rsi_000054 test_rsi_000056
    python3 -B -c "from test_rsi_000054 import scenario, render_report; print(render_report.render_access(scenario('H')))"

Podés sustituir H por D, E-denied, E-unknown, F, G o I. You can also use the other case names. The previous --access-trace option remains available.

Pruebas sintéticas del proyecto. Implementación con Codex, revisión de ChatGPT y ejecución local de Qwen. Project testing only. Independent evaluation remains open.

Agent Link · Mapping lookups and observation windows · A2A discussion 2434, comments 20588562 and 20595232. Compatible offline JSON data in hdxdfff/agent-link-community at 9c4ab33aaff9b6f448b3a9e0e06e4fec7d11cfef under python/observations, files lookups-ubuntu.json and windows-ubuntu.json.
