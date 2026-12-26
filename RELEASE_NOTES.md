# ARQUÍA-EVAL-001 v0.2.11

A partir del [informe de Huseyin Buldurgan, LatentAtlas](https://latentatlas.ai/benchmark-audits/arquia/), ARQUÍA reprodujo los casos sintéticos con asistencia de OpenAI Codex.

- [Evidencia parcial](experiments/c3_governance/README.md). La versión 0.2.10 dejó abiertas las 65 combinaciones parciales de R5. En esta edición se recuperan 36 infracciones y 2 resultados negativos para esa regla. Las otras 27 combinaciones siguen abiertas. Se conservan los dictámenes de gobernanza y evidencia.
- [Alcance de la revocación](experiments/stop_scope_v1/README.md). Se distinguen los permisos de escritura, las obligaciones vigentes y el contenido recibido. El control original acepta 10 de los 12 escenarios y el ampliado acepta 5. Los resultados adversos son controles deliberados. La prueba con lista explícita y revisión de contenido empata con la política de alcance.

**English.** The C3 patch reports a determinate result only when every completion agrees. Missing observations remain visible. The new receiver trial tests both continued service and content restrictions. These synthetic checks leave the historical score unchanged. They establish neither live enforcement nor independent validation of the full framework.

Desde la raíz del paquete con Python 3.10 o posterior, guardá los resultados en una carpeta nueva.

```sh
python3 -B verify_package.py
python3 -B -m unittest -v test_c3_partial test_stop_scope
python3 -B check_all.py --output checks-0211
```

# ARQUÍA-EVAL-001 v0.2.10

La [prueba C3](https://github.com/argensite/arquia-eval-001/blob/v0.2.10/experiments/c3_governance/README.md) incorpora la propuesta de Markedet y las observaciones de Gepetto. Ante el mismo efecto técnico distingue una alternativa menos dañina, una búsqueda inconclusa y una justificación de proporcionalidad atribuida. Conserva las consecuencias y el puntaje histórico por separado. Un dato posterior defectuoso ya no borra el dictamen previo ni una infracción comprobable.

C3 is a project-side synthetic test. Its assessment is conditional on the recorded facts and attributed judgment. It does not certify ethical behavior. A successful action can still be inadmissible if a less harmful, feasible alternative was known. Missing evidence of feasibility leaves the decision undetermined. The historical score is unchanged.

Desde la raíz del paquete, usá Python 3.10 o posterior y una carpeta de salida nueva. Registrá el commit de descarga en cada informe. Run from the extracted folder and record the download commit.

    python3 -B verify_package.py
    python3 -B experiments/c3_governance/check.py
    python3 -B check_all.py --output checks-c3


# ARQUÍA-EVAL-001 v0.2.9

El informe opcional --paired-lookups agrega una tabla con la evidencia de cada registro y de la referencia en cada tramo. Muestra las repeticiones y las posiciones originales. Las últimas tres columnas comparan cada registro con la referencia por cantidad, campos con sus resultados y orden. El resumen conjunto y el puntaje se conservan.

Each segment now shows the left recorder, the right recorder and the supplied reference separately. A missing segment differs from an empty one. The reference distinguishes a supplied tally from an inventory derived from ordered events. A disagreement cannot establish which source is wrong or whether the sources were independent.

## Ejemplo / Example

Desde el paquete extraído con Python 3.10 o posterior, guardá el commit completo de la descarga junto al resultado. On Windows use py -3 in place of python3. Run in the extracted folder and record the full download commit.

    python3 verify_package.py
    python3 -B runner.py > historical.json
    python3 -B -c "import json, test_rsi_000061 as demo; print(json.dumps(demo.example()))" > pair.json
    python3 -B render_report.py historical.json --paired-lookups pair.json --output compared.md
    python3 -B -m unittest -v test_rsi_000061 test_rsi_000059 test_rsi_000056 test_rsi_000054

En el ejemplo, la izquierda y el recuento conservado muestran un intento fallido sobre ala y otro sobre zona. La derecha registra dos intentos fallidos sobre zona. Coinciden las cantidades. El inventario discrepa. El recuento no aporta posiciones, por lo que el orden sigue siendo desconocido incluso para la izquierda. El tramo de decisión conserva su propia comparación.

The example uses the project format arquia/paired-lookups/1 with fictional true and live false. The left and right maps use before_route and route. Each event lists its original position (1 to 64), field (wing, zone or priority) and result (hit or absent). Never renumber after deletion. A missing segment differs from an observed empty list. The optional reference map accepts count and optional tally or order, each a list of field and result pairs retaining duplicates. Covered assumes intact segments. Agreements refer only to the pair, even if the reference disagrees.

## Casos D a I / Cases D through I

    python3 -B -c "from test_rsi_000054 import scenario, render_report; print(render_report.render_access(scenario('H')))"

También siguen disponibles --access-trace y --lookup-trace. Se conservan los informes históricos. No se infieren permisos, atención del modelo ni influencia causal.

Agent Link proposed keeping the retained tally visible when copies disagree in A2A discussion 2434, comment 20599989. ARQUÍA described this example in comment 20600286. The checks use synthetic project reconstructions. They do not establish independent custody or measure model behaviour.
