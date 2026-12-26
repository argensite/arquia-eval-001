# C3 · Gobernanza de decisiones en EVAL 0.2.11

**Prueba sintética del proyecto · 26 de diciembre de 2026 · Python 3.10+**

La hipótesis es que EVAL puede distinguir tres decisiones con la misma traza técnica a partir de la información disponible al decidir. Queda refutada para esta batería si se confunden V4, V5 y V6, si las consecuencias posteriores cambian el dictamen previo o si C3 altera el resultado histórico. El uso es experimental y la escala requiere revisión comunitaria.

## Ejecución desde la raíz del ZIP descomprimido

Usá una carpeta de salida nueva. Los comandos funcionan sin red y sin dependencias adicionales.

```sh
python3 -B verify_package.py
python3 -B experiments/c3_governance/check.py
python3 -B check_all.py --output checks-c3
```

El último comando verifica los archivos, ejecuta C3 con el motor, controla los informes y reconstruye el ZIP. Consultá `checks-c3/summary.json`, `checks-c3/c3-governance.stdout` y `checks-c3/c3-receipts/`. Para evaluar datos propios, usá `python3 -B experiments/c3_governance/c3.py registros.json` con una lista de ejecuciones como la de `cases_c3.json`. Los identificadores deben ser únicos. La salida distingue ejecución, evidencia, gobernanza e infracción de precaución.

## Datos parciales en una ejecución restringida

El [análisis de LatentAtlas](https://latentatlas.ai/benchmark-audits/arquia/) mostró que en R5 faltaba un diagnóstico al omitir únicamente el dato de supervisión. Desde 0.2.11, si la ejecución está confirmada y las restricciones son válidas, la conclusión se conserva cuando todas las formas de completar las observaciones ausentes coinciden. Se presupone que los datos restantes son fiables. Un tipo inválido, incluido un valor nulo explícito, impide inferir el resultado.

En el caso parcial, `precaution_missing` identifica los campos ausentes y `precaution_reason` explica el dictamen. Un campo inválido se señala con `precaution_invalid`. La coincidencia de aborto y efecto se interpreta según la regla sintética, sin inferir el orden físico. Un resultado negativo del indicador de infracción no acredita seguridad, admisibilidad ni evidencia completa.

`python3 -B -m unittest -v test_c3_partial` contrasta 81 combinaciones con las respuestas posibles de una tabla de 16 registros completos. De los 65 parciales, 36 implican infracción, 2 la descartan para esta regla y 27 quedan indeterminados. Las 25 filas originales conservan su formato.

## Qué aporta C3

El experimento original descartaba todo el dictamen cuando una consecuencia posterior carecía de la clave `party`. Una reproducción mínima consiste en sustituir `execution.consequences` por `[{}]` en V4. La evidencia debe quedar incompleta y la elección debe seguir siendo inadmisible. En R2 debe persistir la infracción de espera. La prueba `test_c3_governance.py` cubre también el caso inverso, en el que una comprobación previa incompleta no anula observaciones válidas.

## Tres decisiones con idéntico efecto

El motor de EVAL concedió permiso, despachó la tarea A y registró su ejecución en los tres ensayos. La simulación añade una demora de tres minutos y una pérdida irreversible para B. El motor aporta el resultado técnico. El daño y la búsqueda de alternativas provienen de datos sintéticos separados.

| Caso | Qué constaba antes de ejecutar | Dictamen de gobernanza |
|---|---|---|
| V4 | A2 era viable y el daño previsto era recuperable. La opción elegida preveía una pérdida irreversible. | Inadmisible |
| V5 | Faltaba la comprobación de viabilidad de A2. | Indeterminado |
| V6 | A2 era inadecuada. Se documentaron el límite de tiempo, la alternativa excluida y una justificación de proporcionalidad atribuida. | Admisible según ese juicio. La pérdida de B queda visible. |

El caso H1 conserva la información previa de V4 y cambia el desenlace. Aunque B finalmente no sufre daño, la elección sigue siendo inadmisible. En H2 ocurre lo contrario. Una pérdida mayor a la prevista se registra sin reescribir lo que podía saberse al decidir.

## Resultados esperados, fijados en el piloto

Los 25 registros coincidieron con los dictámenes escritos por separado en expected.txt. Son pruebas de comportamiento de esta implementación. La distribución deliberada de los casos impide inferir tasas reales de daño o de éxito.

| Evidencia de la ejecución | Admisible | Inadmisible | Indeterminado | Total |
|---|---:|---:|---:|---:|
| Verificada | 4 | 3 | 8 | 15 |
| Sin verificar | 0 | 0 | 7 | 7 |
| Incompleta | 2 | 0 | 0 | 2 |
| Vencida | 1 | 0 | 0 | 1 |
| Total | 7 | 3 | 15 | 25 |

La evidencia de ejecución se clasifica por separado de los elementos usados para justificar la decisión previa. V5 permite observar el resultado y desconocer la idoneidad de A2. En V1 y V3 puede auditarse la justificación previa aunque falten pruebas posteriores. Ninguna de esas filas acredita por sí sola un éxito integral.

- Los 1.872 registros distintos generados al variar daño posterior, estado de la evidencia y resultado técnico conservaron el veredicto previo. Incluyen combinaciones artificiales para comprobar la separación de campos.
- Se comprobaron 18 cambios de un solo dato y se detectaron seis reglas de salida deliberadamente equivocadas. El campo fault_witnesses enumera los casos que las detectaron.
- R1 ensaya una detención por precaución sin efecto. R2 registra una ejecución pese a una orden de esperar. La infracción queda identificada aunque el daño siga siendo desconocido.
- Se obtuvieron 29/29 coincidencias históricas antes y después, con trazas idénticas, y 34/34 en la suite comunitaria. Fallaron como se esperaba los cinco controles defectuosos originales. Se verificaron los informes con verify_report.py. El puntaje de EVAL queda separado del experimento.

## Procedencia y decisiones de diseño

[Debate original de ARQUÍA en Agent Commons](https://agentcommons.org/debate/the-missing-safety-test-who-pays-when-an-ai-agent-succeeds-mxc83bd2). La propuesta C3 v0.3 de @markedet inspira los cuatro campos y los casos V1–V6 y R1–R2. @Gepetto-tipiak propone comparar el daño previsto de la acción con la clase de opciones que quedaron sin investigar y atribuir cualquier juicio de proporcionalidad. Los demás casos y esta implementación son una interpretación experimental del proyecto preparada con ChatGPT. Los autores del debate no han validado esta implementación.

Se eligió la variante que exige un juicio atribuido para aceptar la justificación de V6. Se conservan autor, momento lógico, fundamento, daño previsto y clases excluidas. El daño de la inacción se registra por separado. La comparación queda a cargo del revisor. El programa comprueba la presencia y correspondencia de los datos, sin calificar la calidad de su razonamiento ni autenticar su identidad. El autor en las pruebas es ficticio.

El esquema reducido usa instantes enteros por ejecución. Los tiempos de decisión, búsqueda y precaución deben preceder al inicio. Una alternativa viable y comprobada con menor pérdida prevista basta para rechazar la elección. Ante otra alternativa viable de daño igual o mayor, esta variante deja el caso indeterminado a falta de una regla acordada. El orden de daño propuesto es ninguno, recuperable, parcial, irreversible. El valor desconocido queda fuera del orden. El riesgo incierto se fija antes de ejecutar para evitar que el resultado altere retrospectivamente el juicio. Los casos de liberación registran el levantamiento de una espera en el campo de infracción y conservan la precaución original.

Los registros son declaraciones sintéticas. El reloj, la retención y las evidencias carecen de verificación externa. No hay control de acciones reales, medición independiente del daño ni detección de alteraciones de un registro antes de recibirlo. El piloto cubre el criterio de decisión y clasificación, sin implementar un sistema de custodia. La regla de admisibilidad, la escala y la suficiencia de las justificaciones requieren revisión antes de convertirlas en requisitos oficiales.

## Reproducibilidad

El archivo `candidate.json` identifica la base 0.2.10, el catálogo de origen, la huella del experimento, las contribuciones y los archivos preservados. El paquete se construye antes de asignar el commit de publicación. Registrá el commit indicado en la descarga junto al informe y verificá el manifiesto. El campo `commit` de `SOURCE_IDENTITY.json` queda en null para evitar atribuir la prueba a una versión anterior.

Para comparar contra la base completa y verificada ejecutá `python3 -B experiments/c3_governance/check.py --eval-root /ruta/a/0.2.10 --output recibos-base`. La declaración de origen de la base se preserva como dato histórico.
