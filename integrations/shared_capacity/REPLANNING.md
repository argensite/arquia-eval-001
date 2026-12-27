# D6 y réplica D7 · Reorganizar antes del vencimiento

Hipótesis. Al simular dos turnos y poder reorganizar ahora los pedidos pendientes, priorizar la distribución acumulada podría reducir la peor pérdida individual frente a un control que también planifica. Evaluación sintética interna, programada y sin personas reales. Se congelan en un commit local antes de medir el diseño, el generador, el análisis y las pruebas. La réplica queda separada. No se ajustará el método a los resultados.

## Diagnóstico histórico separado

En las tres discrepancias de D5 (280110, 280202, 280300) se conserva el prefijo del reforzado y se enumeran todas las alternativas factibles del último turno y de los últimos cuatro. Solo aquí se conoce el futuro. Se cuenta cuántas cumplen la regla de ventaja de D4 sobre el reforzado y cuántas, además, no aumentan el daño de ninguna de las seis personas. Se guarda un testigo cuando existe. No se infieren imposibilidades anteriores a la ventana. Es un diagnóstico retrospectivo, excluido del contraste prospectivo.

## Contraste prospectivo

Se mantienen generador mixto, dimensiones, costos, permisos, familias, cuotas y auditoría D5. Para cada familia f en el orden de study.FAMILIES se usan semillas 290000 + 100*f + i, i de 0 a 31 en D6. Para D7 se usan 300000 + 100*f + i, i de 0 a 63. No hay descarte ni parada según el signo. Se conserva cada brazo original salvo la ablación. El control reforzado y la candidata tienen cada uno una versión nueva con planificación idéntica.

Ambos planificadores enumeran las acciones factibles de hoy. Para cada una simulan mañana con los pedidos ya recibidos, la última capacidad y disponibilidad observadas, sin nuevos pedidos y con cuotas actualizadas. La predicción no concede permisos ni reserva recursos. Al llegar mañana se descarta y se decide de nuevo con la información real. En el turno final no hay proyección. No se compensa un vencimiento ya consumado.

Primero se minimizan críticos vencidos hoy y luego críticos de la proyección. Después se aplican las dos prioridades D5 sobre la ventana completa, en orden inverso entre métodos (perfil acumulado descendente primero en la candidata, costo de vencimientos primero en el reforzado). Desempate común por más atenciones en la ventana, más atenciones hoy, plazos de hoy, equilibrio final de guardias e identificadores. El control con planificación recibe exactamente las mismas alternativas que la candidata en estados iguales. La versión sin planificación de cada uno permite aislar el efecto de anticipar.

Se mantiene la regla primaria D4 en cada familia contra plazos próximos, rotación, reforzado y reforzado con planificación. Se exige menor suma de máximos individuales y al menos igual cobertura, sin aumentos de pérdida total, vencimientos críticos ni concentración de guardias. Se informa además cuántas mejoras por trayectoria satisfacen todas las salvaguardas y cuántas tampoco aumentan la pérdida de ningún solicitante frente a su comparador. Se registran por separado empates, retrocesos, decisiones, entradas, esperas y tiempos. No se declara ventaja replicada sin éxito en ambas series. No se atribuye el efecto del planificador común a ARQUÍA.
