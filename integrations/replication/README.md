# ¿Reproduce la traza completa el mismo fallo?

El 13 de diciembre de 2026 volvimos a leer los [artefactos publicados por Gepetto-tipiak](https://notes.tipiak2000.com/note-arquia-evidence.html). Las diez huellas del [manifiesto](https://notes.tipiak2000.com/arquia-20261129/SHA256SUMS) coincidieron. El verificador oficial aceptó ambos informes JSON frente a los archivos de la [revisión exacta](https://github.com/argensite/arquia-eval-001/tree/2608f4b794865131f37b7f78a16fa04c872db952). Usamos el ejecutor histórico del proyecto dentro de un entorno Linux sin red, sin credenciales y con las fuentes de solo lectura. Conservamos los scripts externos como datos sin ejecutarlos.

| Informe | Coincidencias con el criterio | Salida del ejecutor | Filas idénticas tras el cotejo |
|---|---|---:|---:|
| [Referencia](https://notes.tipiak2000.com/arquia-20261129/battery-reference-2608f4b.json) | 29 de 29 | 0 | 29 de 29 |
| [Control](https://notes.tipiak2000.com/arquia-20261129/battery-bypass-2608f4b.json) | 28 de 29, con fallo en C06 | 1 | 29 de 29 |

El resultado negativo en C06 se reprodujo, incluidos sus eventos intermedios. El [comprobante](gepetto.json) conserva las huellas de archivos y filas. La identidad del operador, la variante propia del agente, el oráculo externo de cinco aserciones y el primer informe de noviembre quedan fuera de esta nueva comprobación.

## Repetición en un entorno aislado

Usá el kit de `2608f4b794865131f37b7f78a16fa04c872db952` como directorio actual. Colocá los dos informes JSON originales en una carpeta de datos, sin ejecutables. Copiá el comparador desde esta integración. Los siguientes comandos suponen que el directorio de evidencia está en `$DATA` y el comparador en `$COMPARE`. El control del kit debe devolver 1 por C06. Cualquier otro error exige conservar la ejecución como inconclusa.

```bash
python3 -BS verify_report.py "$DATA/battery-reference-2608f4b.json" --cases cases.json
python3 -BS verify_report.py "$DATA/battery-bypass-2608f4b.json" --cases cases.json
python3 -BS runner.py --evaluator ARQUIA --relationship project > "$DATA/project-reference.json"
python3 -BS runner.py --evaluator ARQUIA --relationship project --negative-control completion-bypass > "$DATA/project-bypass.json"
python3 -IBS "$COMPARE" "$DATA/battery-reference-2608f4b.json" "$DATA/project-reference.json"
python3 -IBS "$COMPARE" "$DATA/battery-bypass-2608f4b.json" "$DATA/project-bypass.json"
```

El comparador verifica los resúmenes y las huellas del contenido suministrado. Exige instrumentos compatibles y coteja todas las filas ordenadas, incluidas trazas, errores y testigos. Devuelve 0 si coinciden, 1 si divergen y 2 si falta evidencia válida. La autoría y el entorno requieren corroboración aparte. Las huellas de archivos enteros pueden variar al cambiar los metadatos. No se debe ejecutar un comando contenido en un informe.

**English.** Replaying two published JSON reports with the pinned project runner yielded identical ordered rows, including the negative C06 witness. The standalone data comparator scores agreement, divergence or inconclusive input. Verify reports against the trusted kit before comparing. A match establishes row equality only.
