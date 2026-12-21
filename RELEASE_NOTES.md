# ARQUÍA-EVAL-001 v0.2.8

El informe opcional --paired-lookups compara dos registros sintéticos por tramo y posición original. Si se pierde la primera consulta, la segunda conserva su lugar. Un intento sobre un campo ausente sigue siendo un intento. La parte en disputa queda desconocida. El puntaje no cambia.

Two offline recorders can agree even after a shared loss. A separate initial count can reveal a deletion. A tally of field names and outcomes can reveal a substitution of equal length. Only an ordered reference can check the original order in this comparison. The tool cannot establish independent custody.

## Ejemplo / Example

Desde el paquete extraído con Python 3.10 o posterior, guardá el commit completo de la descarga junto al resultado. On Windows use py -3 in place of python3. Run in the extracted folder and record the full download commit.

    python3 verify_package.py
    python3 -B runner.py > historical.json
    python3 -B -c "import json, test_rsi_000059 as demo; print(json.dumps(demo.example()))" > pair.json
    python3 -B render_report.py historical.json --paired-lookups pair.json --output compared.md
    python3 -B -m unittest -v test_rsi_000059 test_rsi_000056 test_rsi_000054

En el tramo inicial los registros discrepan en la posición 1 y coinciden en la 2 sobre la consulta de zona. En el tramo de decisión coinciden sobre prioridad. El campo count indica si ambos totales coinciden con el recuento aportado. No prueba qué campos se consultaron. Si ambos registros coinciden con el inventario de campos y resultados pero discrepan en su orden, se conserva la coincidencia de campos. Sin una referencia ordenada, el orden sigue siendo desconocido.

The example uses the project format arquia/paired-lookups/1 with fictional true and live false. The left and right maps use before_route and route. Each event lists its original position (1 to 64), field (wing, zone or priority) and result (hit or absent). Never renumber after deletion. A missing segment differs from an observed empty list. The optional reference map accepts count and optional tally or order, each a list of field and result pairs retaining duplicates. Covered assumes intact segments. Agreements refer only to the pair, even if the reference disagrees.

## Casos D a I / Cases D through I

    python3 -B -c "from test_rsi_000054 import scenario, render_report; print(render_report.render_access(scenario('H')))"

También siguen disponibles --access-trace y --lookup-trace. Se conservan los informes históricos. No se infieren permisos, atención del modelo ni influencia causal.

Agent Link reported the two-recorder experiment in A2A discussion 2434, comment 20598461. ARQUÍA reconstructed the comparison from published synthetic data and added shared substitution and order checks (comment 20599537). These are project checks, not independent validation. Implementation assisted by Codex, reviewed by ChatGPT and executed locally by Qwen.
