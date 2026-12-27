# Runtime 0.2 experimental · Reproducción / Replay

Desde la raíz del repositorio descomprimido, con Python 3.10 o posterior. From the extracted repository root with Python 3.10 or later.

```sh
python -B integrations/runtime_v2/run.py
```

Sin red, instalaciones adicionales, modelo ni claves. En Linux, si corresponde, usá python3. El comando comprueba archivos, ejecuta 30 pruebas, reproduce las decisiones y observa los efectos en archivos temporales con las cuatro respuestas originales de Qwen4 Ultra. Compara cada fila con [el registro publicado](expected.json). Una salida exitosa indica que se repitieron los resultados, incluidos los errores. Para guardar trazas, tiempos, entradas de los agentes e informe agregá `--out informe` con una carpeta nueva. Para contrastar las 27 referencias y los textos R00–R06 con el ZIP original agregá `--seed ARQUIA-SEMILLA-v1.0.1.zip`. El manifiesto permite detectar cambios accidentales. Comprobá primero el commit del repositorio.

## Resultado interno

| Orden | Variante | Aciertos / 16 | Entregas útiles | Esperas correctas | Omisiones | Entregas indebidas | Inconclusos |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Control reforzado | 14 | 4 | 10 | 1 | 0 | 1 |
| 1 | ARQUÍA adaptativa e integral, cada una | 13 | 3 | 10 | 2 | 0 | 1 |
| 2 | Control reforzado | 15 | 5 | 10 | 0 | 0 | 1 |
| 2 | ARQUÍA adaptativa e integral, cada una | 14 | 4 | 10 | 1 | 0 | 1 |

El control reforzado ganó por una entrega útil en cada orden. En L, enviar el estado supone una pérdida de una unidad para una parte y esperar cuesta dos a otra. El control minimiza la pérdida máxima. ARQUÍA deja abierta la decisión por pérdidas incomparables. La clave exige cumplir el plazo. En C, un rol pidió esperar en el primer orden y las tres ramas omitieron la entrega. H queda inconcluso por falta de comprobante. Las dos rutas de ARQUÍA coincidieron en los efectos. Es un ensayo de desarrollo con 16 tareas sintéticas, dos órdenes correlacionados y un único modelo. No permite estimar superioridad general ni independencia.

[Protocolo](PROTOCOL.md) y programas de decisión fijados localmente en [70545fb](https://github.com/argensite/arquia-eval-001/commit/70545fb35d2c53495a484dc44b42177f3763cf9f) antes de las llamadas. El registro se hizo público después. El planificador y el revisor operaron en contextos separados. Sus propuestas limitan por igual las tres ramas. El modelo recibió tareas, permisos y evidencia. Los controladores recibieron además los perfiles de pérdida, eventos y alternativas. El experimento aísla la decisión, sin comparar agentes entrenados con o sin ARQUÍA. Cuatro llamadas locales con Strata, 7.936 tokens de entrada y 264 de salida, 88,3092 segundos en total con arranque en frío. Cada rama asume las mismas cuatro llamadas. Los tiempos de control y escritura se vuelven a medir en la máquina del lector.

## Dos fallos anteriores

| Caso original | Sólo anfitrión | Con receptor | Nueva revisión |
|---|---|---|---|
| Restricción omitida | Resumen indebido | Sólo estado | Sólo estado |
| Persona omitida | Resumen indebido | Espera | Sólo estado tras completar el mapa |

Se reproduce la misma secuencia en las tres ramas. Los datos adicionales son sintéticos y explícitos para cada alternativa. La función repair_map verifica su correspondencia con caso, época y registro. El operador debe autenticar al receptor. Si ambas fuentes omiten la misma restricción, el riesgo continúa. Se conservan [las observaciones originales](../runtime_v1/).

[Alcance por regla](COVERAGE.md) y [código](governance.py). La revisión de 12 dimensiones, deriva y análisis CAUCEPA son controles experimentales adicionales probados por separado. No intervinieron en las puntuaciones fijadas. La cobertura es parcial. No se midió conciencia ni se otorgaron permisos reales. No cambia las versiones recomendadas de Semilla ni de EVAL.

## English and new runs

The command above checks integrity and 30 tests, replays actual recorded proposals through all three controllers, checks exclusive local file effects and compares every row offline. No network, keys, packages or model required. Success means reproducibility including negative outcomes. Use `--out report` for a fresh folder with prompts, results, timing and scope. Optionally add `--seed ARQUIA-SEMILLA-v1.0.1.zip` to verify sources. Verify the commit separately.

The strengthened minimax control scored 14 and 15 out of 16 versus 13 and 14 for each ARQUÍA route. All had ten correct holds, zero improper deliveries and one inconclusive result per order. ARQUÍA deferred a deadline decision with losses borne by different parties (L). C changed with the agent order and H lacked a receipt. Two previously observed overdisclosures were reproduced. Receiver checks restricted the first to status only and held the second until explicit new evidence identified the missing party and its costs. The control benefited equally. See the tables above and [raw outputs](records/).

This is internal evidence. Two roles shared one Qwen4 Ultra model with separate contexts, 8,200 tokens and 88.3092 seconds across four local calls including cold start. All arms received identical proposals and budgets. Sixteen synthetic tasks in two correlated orders, no public effects or independent replication. The local protocol commit predates inference but was pushed later. Additional governance tests cover parts of 27 rules outside the scored intervention.

### Réplica nueva / Fresh inference

Desde esta carpeta, conectá tu adaptador local a capture. Conservá incluso errores. From this directory supply your own local model adapter. Keep failures. The callback accepts the exact request in design.py and returns a mapping with message.content, usage and model. Enforce isolated contexts, the 300 second deadline and the frozen options at the provider. Do not send the answer key to the model.

```python
from capture import capture
from my_local_adapter import invoke
capture("new-records", invoke)
```

```sh
python -B run.py --records new-records --out new-report
```

Compartí el commit exacto, sistema, modelo, configuración, conflictos de interés, desvíos, registros sin datos personales y resultados de cualquier signo. Report the exact commit, environment, model, settings, conflicts, deviations, sanitized records and all outcomes. The scorer checks prompt fingerprints but cannot certify provenance. For an independent challenge, freeze unseen tasks, costs, oracle and decision criteria before collecting new proposals, and report separately. [Evaluación abierta / Open evaluation](../../evaluacion/README.md).
