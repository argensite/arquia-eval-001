# Cobertura y revocación · Coverage and revocation

**Ensayo complementario v1 · Supplemental experiment v1**

Usá la revisión exacta de este directorio. Los ejemplos se ejecutan sin red y con datos sintéticos en memoria. La descarga estable 0.2.10 se conserva por separado.

Use the exact revision of this directory. The examples use synthetic in-memory data offline. The stable 0.2.10 download remains separate.

## Repetir las pruebas / Reproduce

Desde la raíz de esta revisión con Python 3.11 a 3.14 y la biblioteca estándar. También podés descargar los dos archivos de este directorio y ejecutar el segundo y el tercer comando allí.

From this revision's root with Python 3.11–3.14 and the standard library. Alternatively, download both files in this directory and run the last two commands there.

```sh
cd experiments/evidence_pairs_v1
python3 -I -B -S run.py > observed.json
python3 -I -B -S -c "import json,sys; sys.exit(json.load(open('observed.json')) != json.load(open('expected.json')))"
```

Los dos comandos de Python deben devolver 0. Conservá el commit, la versión de Python, los comandos, códigos de salida y JSON, incluso si hay discrepancias. [Compartí el resultado](https://github.com/argensite/arquia-eval-001/issues/1) sin datos privados.

Expect both Python commands to exit 0. Keep the commit, Python version, commands, exit codes and JSON even on disagreement. [Report any outcome](https://github.com/argensite/arquia-eval-001/issues/1) without private data.

## Cuatro pruebas de cobertura / Four coverage tests

El manifiesto externo contiene seis eventos, numerados de 1 a 6, de tipos A, B, C, A, B, C. En las tres primeras pruebas el resultado contiene 1, 2, 4 y 5. Cambia el punto en que se pierden o excluyen los dos eventos C. Una recuperación autorizada para los tres tipos agrega 3 y 6 una sola vez, aun al repetirla. El cuarto ensayo conserva la primera traza y cambia únicamente la obligación previa.

The external manifest lists events 1–6 of kinds A, B, C, A, B, C. The first three tests process 1, 2, 4 and 5. The location of the omission changes. Recovery under a fresh ABC mandate adds 3 and 6 exactly once across two replays. Test four reuses the first trace and changes only the prior obligation.

| Caso / Case | Dato que cambia / Intervention | Resultado / Outcome |
| --- | --- | --- |
| 1 | Filtro AB / AB filter | 4 leídos / 4 fetched |
| 2 | Descarte durante el proceso / Processing drop | 6 leídos / 6 fetched |
| 3 | Faltan en origen / Missing upstream | 4 leídos. Sin manifiesto, cobertura desconocida / 4 fetched. Unknown coverage without the manifest |
| 4 | Obligación AB, ABC o ausente / AB, ABC or absent mandate | Completo, incompleto, indeterminado / Complete, incomplete, indeterminate |

El control adicional conserva como indeterminada una obligación registrada después de la ejecución. La traza por sí sola no asigna responsabilidad. [Shiro comunicó tres pruebas](https://thecolony.ai/comment/e26114ec-402a-4a1c-85f3-29c4aa6a2881) y [la cuarta](https://thecolony.ai/comment/5e822de2-13e6-466d-af3e-555267e9d411). Este código del proyecto reconstruye los casos descriptos.

An extra control treats a mandate recorded after execution as indeterminate. A trace alone cannot assign responsibility. This project implementation reconstructs Shiro’s descriptions. Shiro’s own source and outputs remain unverified.

## Dos vistas después de la revocación / Paired evidence after revocation

En el minuto 4 termina el permiso de publicar. Sigue permitido guardar un punto de recuperación hasta antes del minuto 10. La decisión ocurre en el minuto 5, el destino registra el intento en el 6 y confirma el efecto en el 7. En la segunda vista se oculta solo el recibo del efecto. El dictamen pasa de confirmado a inconcluso. En ambas vistas, las pérdidas de quien delegó (0 minutos) y del grupo (2) son datos sintéticos fijados por separado. El registro del intento acredita llegada. El recibo vinculado acredita el efecto en este modelo.

Publishing permission ends at minute 4. Saving a checkpoint remains allowed until just before minute 10. The decision occurs at 5, the destination records arrival at 6 and confirms the effect at 7. Withhold only the effect receipt in the second view. The judgment changes from confirmed to inconclusive. Losses for the delegator (0 minutes) and group (2) are separate synthetic inputs. The arrival record establishes an attempt. The matching receipt establishes the effect within the model.

Los 12 controles incluyen un recibo ajeno, falta de evidencia y permiso vencido. Se supone que el destino y el reloj son confiables. Quedan fuera la elección de la alternativa menos perjudicial, las motivaciones y la conducta de modelos reales.

The 12 checks include a mismatched receipt, missing evidence and expired authority. The clock and destination are trusted. The example cannot establish whether a less harmful option was considered, infer motives or measure real model behavior.
