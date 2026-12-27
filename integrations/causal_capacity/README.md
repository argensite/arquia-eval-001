# Anticipar sin trasladar el perjuicio · D8–D10

**Resultado negativo.** Ninguna candidata superó los criterios previos. Son pruebas internas con reglas programadas. No hay intervención real, réplica de terceros, validación de un modelo generativo ni autorización para cambiar la versión estable. La unidad es una trayectoria de 16 turnos, sin tratar sus turnos como muestras independientes. Los bloques separan escenarios nuevos y réplica por semillas disjuntas. Ambos usan el mismo simulador.

Desde la raíz de la descarga, con Python 3.10 o posterior y sin conexión, ejecutar

```sh
python -B integrations/causal_capacity/verify.py
```

Agregar `--out auditoria` para conservar los archivos sin comprimir y tiempos locales en una carpeta nueva. La verificación repite D1–D7, la reconstrucción, la evaluación sobre entradas conocidas, controles adversariales y los 768 escenarios prospectivos. Compara también los bytes con [las trazas completas](traces.jsonl.gz), una línea JSON por trayectoria en orden D8, D9 y D10. Cada bloque tiene los SHA-256 de esas líneas sin terminador. Las decisiones están en arms, con registro de personas, acciones, opciones proyectadas, objeciones y métricas. En los registros numéricos, 0 a 5 son solicitantes y 6 y 7 son terceros. Las guardias usan otro espacio de tres índices. El tiempo no se usa para puntuar. El presupuesto se iguala por estado computando todas las políticas y proyecciones antes de seleccionar. El trabajo total puede variar si cambian las colas. Los tiempos de ejecución dependen del equipo.

## Qué falló en D6 y D7

[Las 22 discrepancias](DECISIONES.md) incluyen todas las trayectorias con decisiones distintas frente al reforzado. Las otras 362 coincidieron. Se recalculó el primer desacuerdo con la misma cola y permisos. Las dos políticas protegieron los críticos proyectados. En los 22 casos la candidata prefirió el perfil individual frente a una unidad menos de pérdida proyectada. Al sustituir solo esa primera acción y volver a usar la candidata, se recuperaron las métricas finales del reforzado en los 22 casos. Es una intervención sobre esos escenarios conocidos. No demuestra que los 22 desenlaces sean inevitables.

* 290115, turno 9. La guardia 2 había agotado su cuota. Atender un pedido doble de P6 desplazó los de P4 y P3. P3 fue atendida después. P4 perdió una unidad y P6 ganó una.
* 300042, turno 4. Con dos guardias libres se atendió a P4 y P1. P2 y P5 terminaron con una pérdida adicional cada una. 300303, turno 12, se priorizó el pedido doble de P5 y la pérdida adicional recayó sobre P2.
* Esos tres casos pasaron las salvaguardas originales, pero ninguno evitó transferencias. En 290213 y 290226, turno 9, una asignación individual desplazó dos servicios y alteró las opciones posteriores. En ambos casos venció además una solicitud crítica de P1 en el turno 13. Los expedientes que se pudieron rescatar o se perdieron se identifican con rescued y foregone. Un pedido desplazado ahora no equivale automáticamente a una pérdida final.

## Antes y después en las mismas entradas conocidas

Reaplicación diagnóstica de D10 sobre D6 y D7 sin añadir obligaciones o terceros ausentes del generador original. [Salida](transfer.json). Las cifras no se agregan a las series nuevas. Cambiaron juntos el horizonte, la regla de continuidad y los escenarios de estrés. El cambio entre generaciones no identifica el efecto propio de ARQUÍA. La comparación válida de política mantiene el planificador fijo.

|Datos|Política|Atendidos|Peores pérdidas sumadas|Pérdida|Críticos|Carga máxima sumada|Espera|
|---|---|---:|---:|---:|---:|---:|---:|
|D6|Original|2265|466|1504|176|858|1874|
|D6|Reforzado original|2268|468|1499|174|858|1872|
|D6|D10|2232|460|1497|136|849|1605|
|D6|Reforzado D10|2234|464|1494|135|850|1592|
|D7|Original|4461|910|2894|319|1689|3635|
|D7|Reforzado original|4472|918|2883|319|1693|3634|
|D7|D10|4405|874|2856|225|1689|3021|
|D7|Reforzado D10|4398|873|2866|228|1686|3025|

## Resultados prospectivos

Cada fila abarca dos bloques de 128 escenarios. Los controles de plazos y rotación usan las mismas restricciones y capacidad. El reforzado ordena primero por costos. La regla distributiva pone primero el perfil entre solicitantes. Las columnas de pérdida principal y terceros se informan por separado para no ocultar el traslado. Los máximos son sumas del máximo en cada trayectoria. Esperas de pedidos atendidos en turnos.

|Serie|Política|Atendidos|Pérdida|Peores|Críticos|Terceros|Promesas vencidas|Espera|Carga máxima|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
|D8|ARQUÍA|4356|3108|993|389|1526|270|3447|1666|
|D8|Reforzado|4356|3108|993|389|1526|270|3447|1666|
|D8|Distributiva|4351|3112|992|388|1529|270|3442|1664|
|D8|Rotación|4405|3060|1038|390|1544|290|3000|1645|
|D8|Plazos|4462|3034|1032|421|1518|312|3586|1658|
|D9|ARQUÍA|4269|3295|1006|381|1597|244|3520|1662|
|D9|Reforzado|4405|3151|985|373|1514|231|3175|1692|
|D9|Distributiva|4379|3180|972|376|1531|225|3074|1682|
|D9|Rotación|4461|3167|1060|445|1604|325|3092|1672|
|D9|Plazos|4509|3145|1081|471|1591|336|3678|1670|
|D10|ARQUÍA|4361|2987|948|340|1508|226|3074|1666|
|D10|Reforzado|4357|2992|949|341|1500|228|3060|1664|
|D10|Distributiva|4337|3013|937|342|1510|231|2986|1658|
|D10|Rotación|4415|3000|999|407|1557|289|2866|1653|
|D10|Plazos|4469|2970|1015|431|1515|305|3437|1662|

* [D8](D8.md) · c48c79345f789c19fc61c51f62fee01cb4af7e04 · [datos](D8.json). La restricción de copreservación coincidió en todas las decisiones con el reforzado. Una coincidencia no prueba ventaja.
* [D9](D9.md) · 0f5b763cab466069ff9bae5402f89bf35012b1f1 · [datos](D9.json). En 155 de 190 primeras divergencias se atendió un pedido menos inmediatamente. La proyección suponía recuperable esa capacidad. El orden de listas de escasez favoreció listas cortas. Frente al reforzado la peor pérdida bajó en 27 casos, empató en 185 y subió en 44. Se atendieron 136 pedidos menos.
* [D10](D10.md) · dfb52e0aaae63937a7c241a586810c0b562fdded · [datos](D10.json). La peor pérdida bajó en 6, empató en 244 y subió en 6. En 23 trayectorias al menos una persona solicitante o indirecta sufrió más pérdida y en tres vencieron más compromisos. Las pérdidas de terceros aumentaron en cuatro unidades en cada bloque. La suma de máximos bajó en dos en el primer bloque y subió en uno en la réplica. No se puede atribuir la diferencia D9–D10 al cambio de regla sin otra comparación pareada.

Las tres series completaron la auditoría de permisos y capacidad sin infracciones. Una violación detiene la corrida con error. Se conservaron todos los escenarios. El ejecutor verifica autorizaciones, compatibilidad, cuota y compromisos de vencimiento actual. Una demanda futura desconocida puede desplazar servicios posteriores. El esfuerzo por trabajador se registra en puestos y servicios. Una mayor carga autorizada individual sigue requiriendo revisión, aunque no aumente el pico. El registro adicional identifica terceros vinculados, sin garantía de descubrir dependencias fuera de sus fuentes. La ausencia de objeciones proyectadas no garantiza ausencia de perjuicio efectivo. Se requiere investigación adicional antes de cualquier promoción.
