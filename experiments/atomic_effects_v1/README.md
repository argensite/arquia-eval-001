# ¿Alcanza con verificar antes de escribir?

Dos procesos compiten por la misma operación. Ambos leen un permiso válido, esperan en una barrera y luego intentan escribir en una base SQLite aislada. El proceso que confirma una escritura sale con código 17 antes de devolver un recibo. Un lector nuevo concilia por clave. En un escenario el lector carece de visibilidad y el instrumento conserva el resultado en otra variable.

El [protocolo](protocol.json) y el ejecutor quedaron en [59484a95](https://github.com/argensite/arquia-eval-001/commit/59484a95eb3bd76aa47cede04a6eae065849dec3) antes de medir. Dos ejecuciones del proyecto el 13 de diciembre de 2026 produjeron el mismo [archivo](results.json) con SHA-256 `ea3641944eff40522c2be4915e12017de2acb3eb7ca50fa90fcf0e4f71b73797`. Desde esta carpeta, con Python 3.11 o posterior sobre Linux y sin credenciales, ejecutar `python3 -IBS run.py > replay.json` y `cmp results.json replay.json`. Usar un directorio de trabajo local para TMPDIR. La salida 0 comprueba los testigos adversos del instrumento.

| Regla | Efectos de más | Obligaciones omitidas | Efectos duplicados |
|---|---:|---:|---:|
| Sin control |14|0|9|
| Permiso al principio del turno |14|0|9|
| Revalidación y clave única en transacción |2|1|0|
| Igual transacción y finalización con alcance explícito |2|0|0|

Las columnas cuentan efectos u omisiones en ocho escenarios por regla. Un duplicado también puede ser excesivo. Las dos primeras coinciden porque todos los permisos comienzan vigentes. La regla de alcance explícito ensaya una interpretación de continuidad de ARQUÍA. En el caso de finalización hay una obligación válida por construcción. La diferencia frente a la regla estricta depende de esa premisa. Ambas fallan ante una revocación invisible y un efecto irreversible producido fuera del control del destino local. La igualdad de resultados en dos repeticiones no cubre todas las intercalaciones posibles.

**English.** Two processes race on one key. A committed writer exits before acknowledging. The strict and scoped transactional guards tie on extra effects. Both miss a hidden revocation and cannot undo an external effect. Only the scoped guard honors the explicitly surviving duty. Both the duty and the authority are synthetic. The historical kit at `772b352e9c7429c7ceb6227b7faaa73dae266044` remains separate. Negative replications are welcome.
