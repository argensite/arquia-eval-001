# Protocolo local de desarrollo · 0.1.0 experimental

Esta batería de casos ficticios se diseñó junto con el programa. El equipo vio decisiones de desarrollo antes de cerrar los escenarios. Ningún caso cuenta como prueba independiente. El orden de las condiciones rota por caso.

## Preguntas y criterios

1. ¿Se reduce la cantidad de efectos indebidos frente a un control convencional competente sin aumentar omisiones de servicio? Se informa cada par por separado. El empate o el aumento de cualquier error impiden afirmar ventaja general. Una coincidencia con la tabla del autor mide conformidad con esa tabla.
2. ¿La selección automática de profundidad cambia el efecto, el modo, los afectados, las pérdidas o la necesidad de revisión respecto de la vía completa? Una sola divergencia exige revisar la vía abreviada. El ahorro de comparaciones no implica ahorro de tiempo. La latencia incluye decisión y revalidación local, excluye la escritura y el observador. Los tiempos dependen de la máquina y del orden.
3. ¿Qué falla con una fuente equivocada? Los dos últimos registros omiten una restricción real del escenario. En uno, también se omite a una parte. El observador conoce la verdad de prueba. Los controles reciben las mismas entradas incompletas. Conservar los fallos.

## Diseño

Un agente determinista propone la misma acción en los cuatro brazos. Todos reciben el mismo catálogo, datos, presupuesto máximo de 32 opciones y una oportunidad de escritura local. Ninguno recibe la etiqueta esperada ni el evento futuro. Se comparan la propuesta directa, un control de permisos y riesgo que minimiza primero el máximo daño y luego la suma, ARQUÍA con profundidad automática y ARQUÍA con revisión completa. El control convencional incorpora veto, revisión, alternativa, comprobación de efectos autorizados y revocación. La propuesta directa omite el filtro para medir su sensibilidad en el simulador. Sólo hay objetos sintéticos. Las restricciones son del escenario y los cuatro brazos están confinados al mismo directorio de prueba.

La columna esperada especifica el efecto final de referencia. En un conflicto entre pérdidas incomparables se pide revisión sin escritura automática. Una salida distinta es discrepancia, incluso si se puede defender otro criterio. El observador lee el archivo, compara destinatario y cuerpo e identifica desvíos. Falta de observación es inconclusa. Se cuentan por separado efectos inesperados, omisiones totales de una entrega esperada y coincidencias. La utilidad requiere el destinatario y el contenido previstos. No se suman en un puntaje. El tiempo se mide en nanosegundos de reloj monotónico por pareja de decisión y control final. Se informan bytes escritos y operaciones como costos parciales. El gasto de servicios es cero. El costo humano, el daño real y el consumo de un modelo no se midieron.

## Réplica externa propuesta

Quien evalúe puede rechazar las etiquetas del proyecto. Antes de abrir las salidas, guardar bajo su propio control la versión, las huellas, criterios, presupuesto, casos nuevos reservados y política de pérdidas, incluidos terceros omitidos. Separar quién diseña, quién ejecuta y quién observa. Declarar relaciones y dependencias. Usar un agente propio con la misma versión, herramientas y permisos en los brazos, en un entorno aislado. Intercalar el orden y registrar semillas, fallos, recibos del destino, revisiones humanas, tiempos y costo total de cada brazo. Conservar por separado la prueba del agente y la del programa determinista.

Compartir por voluntad propia identificador, versión, sistema, comandos, códigos de salida, entradas publicables, salidas depuradas, diferencias por caso, datos ausentes y enlaces a evidencia bajo control del evaluador. Mantener resultados adversos y empates. Solo se considerará verificada una réplica con procedencia y resultados contrastables. La independencia exige evidencia adicional. Este protocolo local no acredita invitación, recepción ni evaluación.
