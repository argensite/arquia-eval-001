# DSG ONE · Qué se sabe después de un error de ejecución

19 de diciembre de 2026 · Ensayo de ARQUÍA con asistencia de IA · [Resultados](results.json) · [Prueba reproducible](observe.py) · [Alcance autorizado](https://github.com/argensite/arquia-eval-001/issues/42#issuecomment-7779829324)

**Un bloqueo por error de ejecución deja abierto el resultado.** Para decidir si se puede repetir una operación, primero hace falta consultar qué ocurrió con el trabajo original. En este ensayo la única fuente del dato sobre el efecto fue un simulador local.

Usamos el mismo pedido J1, el mismo plan y el mismo permiso sintético en cinco entornos lógicos separados. Cada uno recibió una llamada. Al terminar, volvimos a abrir el archivo de comprobantes de ese caso. El simulador conservó por separado la confirmación disponible. En los tres casos con error, el núcleo nunca recibió esa confirmación.

| Respuesta del adaptador | Observación del simulador | Decisión | Comprobantes al reabrir |
| --- | --- | --- | ---: |
| Aplicada | Sí | ALLOW | 1 |
| Sin cambio | No | ALLOW | 1 |
| Error | Desconocida | BLOCK | 0 |
| Error | Ausencia confirmada | BLOCK | 0 |
| Error | Efecto confirmado | BLOCK | 0 |

En las dos llamadas que devolvieron un resultado, comprobamos la relación entre decisión, plan, ruta, agente, pedido, resultado y registro persistente. Una respuesta válida puede comunicar que la acción no produjo cambios. En las otras tres llamadas la decisión completa fue idéntica. El dato J1 lo aportó la prueba. El programa de prueba hizo una sola llamada por caso y volvió a leer el archivo. La recuperación automática y la deduplicación del Broker siguen sin comprobarse.

## Resultados por alcance

| Prueba | Resultado por versión de Python |
| --- | --- |
| Batería principal de DSG, incluida la integración con Mesh | 30 de 30 |
| Pruebas propias de Mesh Monitor | 25 de 25 |
| Verificador sintético R7.2 | 11 casos, 5 regresiones, 4 controles de tipos y 4 de infracciones simultáneas. Las ocho últimas filas coinciden con el informe de DSG. |
| [Ensayo inicial de ARQUÍA](https://github.com/argensite/arquia-eval-001/tree/21e7750dd6f5bde7044b5b5b98832e85c3749c7e/evaluacion/dsg_runtime_probe_20261218) | Las diez observaciones coincidieron, incluidas las adversas. |
| Nueva comparación | Cinco escenarios, idénticos en las cuatro versiones. |

Probamos Python 3.11.15, 3.12.13, 3.13.14 y 3.14.4 en Linux. Se cotejaron 58 archivos contra Git y 22 entradas del manifiesto de Mesh. Con Python 3.14.4 también repetimos la lectura de R6 y la autoprueba de R7.1. R6 conserva el efecto sin autorización posterior a la revocación. R7.1 reprodujo la salida publicada. El control de R7.2 conserva el fallo histórico.

## What can be concluded

The same execution error and empty evidence file were compatible with three distinct synthetic observations. The failed claim in the JSON concerns the sufficiency of the returned information. DSG made no promise that the public core would reconcile those histories. A caller should retain the original job and seek a separate outcome observation before considering another dispatch.

| Claim | Finding |
| --- | --- |
| The core rejects a new request after entitlement expiry | PASS. In the baseline, an earlier dispatch produced a synthetic effect after expiry. Whether it had fresh authority then remains UNKNOWN. |
| A successful return links the decision, payload and result to the reopened file | PASS in both return cases. Acknowledgement of no change still produced one record. |
| The execution error alone distinguishes the three outcomes | FAIL. The effect remains UNKNOWN without an observation. |
| Operational revocation, signed approval of the exact action, signed permission to finish, durable Broker reconciliation and duplicate prevention | UNSUPPORTED by this public test surface. A plan hash, an approval identifier and a time limit answer different questions. |

The baseline also observed two effects after two explicit calls. The fixture supplied the effect identifier. There is no documented idempotency contract for it. The tests used no production services, independent provider observation or live AWS environment. The [DSG materials index](https://github.com/argensite/arquia-eval-001/issues/42#issuecomment-7856759961) and [follow-up](https://github.com/argensite/arquia-eval-001/issues/42#issuecomment-7861570299) describe the outstanding Broker package. The additional revision mentioned there is outside the current execution permission.

## Reproduction within the applicable permissions

The [DSG source](https://github.com/tdealer01-crypto/DSG-Spacetime-Source/tree/1cea71b4446120b7d87bc7739fecbd314edcf328) has its own license. ARQUÍA's evaluation permission is specific to ARQUÍA. Only our own probe, observations and references are included here.

Use an isolated disposable Linux environment with loopback only, no credentials, a writable temporary directory and a fresh virtual environment. Pre-stage offline wheels for cryptography 51.0.1, pydantic 2.14.4, pytest 9.2.0, hatchling 1.33.0, editables and their dependencies. Set PIP_NO_INDEX=1 and point PIP_FIND_LINKS to those wheels. From the pinned source root, with REPORT pointing to this directory and BASELINE to the pinned ARQUÍA probe above, run

```sh
python -m pip install -e '.[dev]'
python -m pip check
pytest -q
python -m pytest -q integrations/mesh-monitor/tests
python -I -B "$BASELINE/arquia_runtime_probe.py" src/dsg_spacetime/runtime.py > "$TMPDIR/baseline.json"
python -I -B "$REPORT/observe.py" > "$TMPDIR/observation.json"
```

Compare the baseline's results array and the new JSON array with baseline_observations and matched in [results.json](results.json). Ignore only the baseline environment metadata. The new probe checks runtime and storage hashes, uses an ephemeral test key and requires assertions. The two adapter returns affirm or deny an effect. The other three cases model a missing acknowledgement and read the fixture's confirmation separately after execution. All cases use separate evidence files within one process. No provider recovery occurs on reopen.

Run the following commands from their respective pinned directories in the same offline environment. The JSON records SHA-256 digests of standard output under r6.log, r71.log, self.log and r72.log, respectively.

- [R6](https://github.com/tdealer01-crypto/dsg_doi/tree/c3609c52ab520c8a116eaf6e8e220079674d200c/arquia-eval-001/r6-trace-supplement) · `python -I -B -S verify_trace.py`
- [R7.1](https://github.com/tdealer01-crypto/dsg_doi/tree/5dbf7e5dfca61ce9d2480b402a714cde51473694/arquia-eval-001/r7-1-preflight) · `python -I -B verify_r7.py --self-test`
- [R7.2](https://github.com/tdealer01-crypto/dsg_doi/tree/562511ea7afa81a623e97406b11c94d16263e308/arquia-eval-001/r7-2-preflight) · `sha256sum -c SHA256SUMS`, `python -B verify_r7.py --self-test` and `python -B test_r72.py`

For a future Broker trial, keep J1 fixed, record dispatch count before and after reconciliation, restart the worker, and read the same job again. Preserve an unknown outcome until a linked observation arrives. Check signed finish authority separately from permission to start. Report unsupported cases and adverse findings.
