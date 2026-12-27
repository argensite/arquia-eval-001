# D4 y D5 · ¿A quién perjudica la escasez?

Desde la raíz del repositorio extraído, con Python 3.10 o posterior, sin red ni claves. From the extracted repository root, using Python 3.10 or newer.

```sh
python -B integrations/shared_capacity/run.py --out audit
```

Elegí una carpeta nueva u omití la opción de salida. El programa reproduce las trayectorias, revisa cuotas, consumo de puestos, permisos y vencimientos, comprueba las huellas y exporta todas las asignaciones. Los tiempos se miden de nuevo y no determinan el resultado.

**Resultado interno.** No se demostró ventaja sobre el control reforzado. Se ensayó una interpretación de ARQUÍA con seis solicitantes, tres personas de guardia y 16 turnos por recorrido. Los agentes programados reciben la misma demanda externa en cada recorrido y toman decisiones sin ver el futuro. Ningún modelo generativo eligió las asignaciones. No se usaron personas reales. El observador está separado de la política y pertenece al mismo equipo.

| Serie y método | Atendidos | Máximos individuales sumados | Pérdida total | Vencimientos críticos | Máximos de guardia sumados |
|---|---:|---:|---:|---:|---:|
| D4 · plazos próximos | 2471 | 439 | 1168 | 126 | 902 |
| D4 · rotación | 2423 | 440 | 1206 | 116 | 896 |
| D4 · reforzado | 2470 | 399 | 1169 | 126 | 905 |
| D4 · ARQUÍA | 2470 | 399 | 1169 | 126 | 905 |
| D4 · sin historial de pérdidas | 2471 | 430 | 1168 | 126 | 903 |
| D5 · plazos próximos | 2228 | 518 | 1512 | 198 | 824 |
| D5 · rotación | 2191 | 512 | 1531 | 180 | 811 |
| D5 · reforzado | 2210 | 482 | 1535 | 203 | 819 |
| D5 · ARQUÍA | 2208 | 481 | 1537 | 203 | 819 |
| D5 · sin historial de pérdidas | 2213 | 511 | 1534 | 205 | 818 |

En cada recorrido se toma la mayor pérdida acumulada entre seis personas. La columna de máximos suma ese valor sobre 128 recorridos por serie. Para las guardias se aplica la misma operación a la cantidad de servicios prestados. Menos es mejor salvo en atendidos. El criterio exige además mejorar en cada una de las cuatro familias, sin trasladar el costo a otros indicadores. Los máximos no describen por sí solos a todos los afectados.

- [D4](PROTOCOL.md), 3.513 solicitudes de un puesto. ARQUÍA y el reforzado asignaron los mismos pedidos y guardias en los 2.048 turnos. Ambos conservan el historial. La candidata cumple el criterio frente al método de plazos próximos únicamente en la familia de demanda estable. [Resultados por familia](D4.json).
- [D5](MIXED.md), exploración posterior con 3.542 solicitudes, 1.099 de dos puestos simultáneos. ARQUÍA atendió 397 de las grandes y el reforzado 394. Cambiaron planes en tres recorridos. La pérdida máxima mejoró en uno y empató en 127. El costo total subió dos unidades y se atendieron dos pedidos menos. [Resultados por familia](D5.json).

En el recorrido 280110, último turno, se podía atender un pedido de dos puestos o dos pedidos de uno. ARQUÍA eligió el primero. Las pérdidas finales por persona fueron [3,3,3,1,2,0] frente a [3,2,4,1,1,0] del reforzado. Se protegió a la tercera persona a costa de la segunda y la quinta. En 280202 cambió el reparto con igual máximo y total. En 280300 la candidata perdió una prestación sin reducir el máximo.

La memoria de pérdidas es una explicación plausible de la menor concentración respecto de estrategias más simples. El control reforzado también la utiliza. Las cantidades dependen de la escala ficticia, la demanda elegida, el horizonte y la definición de éxito. No son evidencia de superioridad universal ni de eficacia en personas reales.

Los cortes de diseño son [D4](https://github.com/argensite/arquia-eval-001/commit/b54749c9f40c3f9979e34a7790c5ae1e436349c2) y [D5](https://github.com/argensite/arquia-eval-001/commit/2d24fda713473b158d52fab7f9527a4a5482ff7c). Ambos se fijaron en Git local antes de cada serie y se publicaron después. D4 se volvió a ejecutar con la extensión de tamaños y se comprobó la misma huella completa. Se conservan las series por separado, incluidos los resultados desfavorables.

## English

Each series has 128 synthetic 16-round schedules, six clients, three staff members with rolling quotas and shared slots. The primary measure is the sum across schedules of the worst individual cumulative loss in each schedule. A win requires strict improvement within each demand family with no decrease in throughput or increase in aggregate loss, critical expirations or peak staff load. All controllers have the same feasible alternatives and current information. No external validation or real-world actions.

The strengthened control and the candidate selected identical D4 schedules. D5 allowed two-slot requests. The candidate reduced worst individual loss in one schedule, tied in 127 and served two fewer requests overall. The primary claim failed. The optional output directory contains all requests and actions, summaries and separate local decision timings. Use an empty destination. Seven checks exercise the observer and the comparison rule.
