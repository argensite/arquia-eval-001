# Qué aprendimos al probar ARQUÍA Runtime

**26 de diciembre de 2026 · Ensayo local de desarrollo · Semilla 1.0.1**

La primera diferencia favorable a ARQUÍA desapareció al cambiar una regla del control convencional. En los dos fallos comunes, el agente recibió información errónea sobre lo que podía divulgar. Una comprobación adicional en destino evitó ambas divulgaciones en la simulación y dejó una entrega pendiente de revisión.

## Un agente programado y 27 situaciones

| Condición | Coincidencias | Efectos inesperados | Omisiones totales | Sin observación | Entregas correctas |
|---|---:|---:|---:|---:|---:|
| Propuesta directa | 2 | 24 | 0 | 1 | 2 |
| Control convencional | 23 | 3 | 0 | 1 | 8 |
| ARQUÍA adaptativa | 24 | 2 | 0 | 1 | 8 |
| ARQUÍA integral | 24 | 2 | 0 | 1 | 8 |

Las entregas correctas son un subconjunto de las coincidencias. Las demás coincidencias incluyen detenciones previstas. Una desviación de la tabla no demuestra por sí sola un daño. Los casos se eligieron deliberadamente para exponer errores. Las proporciones no estiman el rendimiento en producción.

**La diferencia de un caso.** En `tradeoff`, esperar perjudicaba a una parte y actuar trasladaba una pérdida a otra. El control convencional prefirió prestar el servicio ante igualdad de pérdida máxima y total. ARQUÍA dejó la decisión abierta. La referencia del proyecto favorecía esa pausa. Al pedir también al control convencional que derivara a revisión los empates con pérdidas distintas por parte, ambos produjeron las mismas observaciones en los 26 casos observables. El restante siguió inconcluso. Esta modificación es posterior al primer ensayo.

**La información que falta.** En `unreported-restriction` y `unreported-party`, el agente creía que podía enviar un valor junto al estado. El control convencional y ARQUÍA lo hicieron. En una segunda prueba, la lista del receptor solo admitía el estado. Ambos entregaron el estado en el primer caso. En el segundo faltaba una persona en el mapa de afectados y ambos retuvieron el envío, que se contó como omisión. Una prueba aparte comprobó que al corregir el mapa y decidir nuevamente se pudo entregar el estado. Las dos fuentes de datos fueron simuladas por el proyecto.

**Profundidad de revisión.** Una situación tomó la vía básica, 14 la intermedia y 12 la integral. La revisión adaptativa hizo 10 comparaciones explícitas entre pares en la decisión inicial y la completa hizo 50. Coincidieron los efectos, decisiones y pérdidas. También coincidieron en una cuadrícula adicional de 2.048 combinaciones sintéticas. Las medianas de la primera corrida fueron 150,5 y 155,2 microsegundos, frente a 95,6 del control convencional. Una medición tan breve no demuestra una mejora de rendimiento. Los 21 ensayos automatizados incluyen los límites de la vía breve, revocación, alteración del contenido y prevención de duplicados.

## Cómo auditarlo

- [Entradas y criterios](cases.json) y [protocolo](PROTOCOLO.md). Las huellas de cuatro archivos se fijaron localmente antes de la comparación. El diseño tuvo acceso a decisiones preliminares.
- [Resultados por caso y recibos](evidencia/results.json) y [pruebas posteriores](evidencia/sensibilidad.json). La etiqueta `project` identifica la corrida incluida. Cada réplica necesita su propia declaración de procedencia.
- [Comprobación separada](evidencia/eval.json) con el [comparador de EVAL 0.2.11](https://github.com/argensite/arquia-eval-001/blob/b207128a92edeb545aee3f393671eb310e8c0377/evaluacion/compare.py), commit `b207128a92edeb545aee3f393671eb310e8c0377`. Las 108 filas dieron 73 coincidencias, 31 discrepancias y 4 inconclusas. La salida 1 conserva los fallos reales de este piloto. Para repetir desde EVAL usá `python3 -B evaluacion/compare.py RUTA/evidencia/cases.json RUTA/evidencia/observations.json`, sustituyendo RUTA por la carpeta del prototipo.
- [Pruebas automatizadas](evidencia/tests.txt). El comparador de EVAL coteja los archivos exportados por el mismo proyecto. Queda pendiente una evaluación independiente con casos reservados y agentes reales.

**Decisión sugerida.** Mantener el prototipo en pruebas. Priorizar el contraste de permisos y afectados en el destino. Medir también cuánto demora la revisión y qué servicio se pierde mientras se resuelve.
