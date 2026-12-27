# ¿Puede reducirse la peor pérdida sin transferirla?

**Resultado negativo en los cuatro bloques.** Desde la raíz, con Python 3.10
o posterior, ejecutar `python -B integrations/continuity_d11/verify.py`.
Verifica las huellas, reproduce D1–D12, recalcula el contraste retrospectivo
y coteja las trazas completas. El éxito del comando acredita reproducibilidad.
Los veredictos de eficacia están en D11.json y D12.json. En CI la regresión
anterior ya corre en quality y el complemento usa --only-new.

## Antes y después sobre casos idénticos

En la repetición retrospectiva de los 256 originales de D10, el número de
casos con mayor pérdida que el reforzado para algún solicitante pasó de 23
a cero tanto con D11 como con D12. Para dependientes pasó de 13 a cero.
[Detalle por caso](retrospective.json), con primer desvío en base cero,
pedidos postergados, vencimientos adicionales y diferencias por persona.
Son datos de diseño. No sumarlos como evidencia prospectiva.

En los nuevos casos D11, D10 habría cambiado 45 trayectorias con perjuicio
para alguna de las ocho personas en 21 casos, incluidos 9 con daño a
dependientes. La suma de pérdida de dependientes de D10 fue incluso 7
unidades menor que la del reforzado. Esa suma oculta los nueve perjuicios.
D11 cambió dos trayectorias, dejó cero aumentos por persona y redujo de 9 a
8 la pérdida del dependiente 6 en la semilla 1110307. La del 7 siguió en 5.
Ninguna reducción del máximo de los solicitantes.

D12 cambió nueve trayectorias en sus propios casos. D11 habría cambiado
una. Hubo nueve sustituciones, tres devoluciones y ningún abandono de la
referencia en la candidata. Las pérdidas empataron. Hubo mayor espera
para alguna persona en cinco casos y mayor esfuerzo de algún trabajador
en dos. El costo de planificar también subió frente a D11 por la segunda
simulación común. Las cifras de trabajo miden opciones exploradas, no CPU.
El mismo algoritmo de búsqueda se ejecuta para todos en cada estado. Los
estados y por tanto el trabajo efectivo pueden diferir entre trayectorias.

| Bloque | Atenciones | Pérdida | Críticos | Suma máximos | Terceros candidata / reforzado | Espera candidata / reforzado |
|---|---:|---:|---:|---:|---:|---:|
| D11 inicial |2223|1516|159|480|728 / 728|1573 / 1573|
| D11 réplica |2178|1525|175|483|722 / 723|1626 / 1627|
| D12 inicial |2231|1534|185|494|761 / 761|1646 / 1642|
| D12 réplica |2219|1509|172|464|746 / 746|1609 / 1607|

Las cuatro primeras métricas coinciden entre candidata y reforzado. En cada
serie hay 0 victorias, 256 empates y 0 derrotas por máximo individual.
Cero aumentos en pérdida por persona, número de compromisos vencidos o
violaciones de autorización frente al reforzado. Quedaron 250 compromisos
vencidos en D11 y 218 en D12. Las esperas miden solo los pedidos atendidos.

| Serie y método | Atenciones | Pérdida | Críticos | Suma máximos | Suma picos de personal |
|---|---:|---:|---:|---:|---:|
| D11 candidata y reforzado |4401|3041|334|963|1686|
| D11 plazos |4511|3046|449|1053|1674|
| D11 rotación |4432|3085|409|1046|1662|
| D11 distributiva |4374|3065|331|946|1682|
| D12 candidata y reforzado |4450|3043|357|958|1713|
| D12 plazos |4552|3038|454|1051|1684|
| D12 rotación |4497|3065|426|1050|1684|
| D12 distributiva |4421|3073|358|943|1704|

La menor cobertura frente a plazos y rotación también impide afirmar una
ventaja global. Conservar el criterio original por familia y bloque.
La protección observada puede deberse a lo poco que cambiaron las decisiones.
Una tercera persona ausente de todas las fuentes sigue sin ser detectable.
Las dos réplicas son internas, con escenarios sintéticos y sin validación externa.

## Custodia

Prerregistro D11 en 6516754, resultados 5109d11. D12 en 6cc5698, corrección de
importación 3a88c79 antes de generar casos, resultados f7fd963. Los archivos
*-pairs.json guardan diferencias frente al reforzado y el brazo anterior en
las mismas semillas. Los .jsonl.gz contienen una línea JSON por semilla, con
entradas, menús, objeciones, acciones y auditoría de los cinco brazos. SHA-256
por línea sin salto en cada bloque. La opción --record es exclusiva del cierre
inicial y rechaza reemplazos. No se cambia versión ni distribución estable.

## Diagnóstico posterior con futuro conocido

El módulo hindsight.py se ejecuta aparte del planificador y después de las
series. En los 512 casos se fijaron los primeros doce turnos del reforzado.
En los últimos cuatro se buscaron secuencias admisibles con los eventos reales
ya conocidos. Para cada caso se detiene al hallar la primera que reduce el
máximo respecto al reforzado, satisface study.advantage y no aumenta la
pérdida de ninguna de las ocho personas. Además se excluye incumplir una
promesa que el reforzado cumplía, incluso si se recuperaba otra. Se podan
únicamente deterioros irreversibles o cobertura inalcanzable incluso sumando
todos los puestos restantes. El auditor original verifica cada testigo.

[Resultados completos](hindsight.json). Se hallaron 8 secuencias en D11 y
6 en D12. En cinco de las catorce el primer cambio conservó los pedidos y
cambió la asignación de personal. En ocho se recuperó algún pedido aún
desconocido al tomar la primera decisión distinta. Ocho de las secuencias
aumentaron la espera total. Cinco dejaron sin atender otro pedido aunque
no aumentó la pérdida acumulada por persona. Los valores first cuentan desde
cero. Los testigos no son necesariamente óptimos. Un resultado vacío solo
descarta las soluciones dentro de esta ventana y estas restricciones.

Esto sugiere investigar la asignación de guardias ante demanda incierta.
El diagnóstico no demuestra que pueda identificarse en línea qué alternativa
servirá. No se lo cuenta como victoria ni se vuelve a utilizar ningún caso
de estas series como evaluación prospectiva.
