# Receptor #88 · protocolo antes de la primera ejecución

Extensión separada del PR #94, fijada sobre 5d41029. Usar notify de ese
ensayo. Redis 7 en contenedor local efímero, sin red externa, persistencia
AOF y sincronización en cada escritura. El efecto es una entrada por orden
en una lista Redis. El único servicio permitido es B para la persona y ruta
vinculadas a la orden sintética, versión inicial 1. Sin permiso de finalización
especial. Revocar a versión 2 es el primer comando de la notificación.
El receptor serializa comprobación y efecto mediante Lua. El evaluador
consulta después por otra conexión la autoridad y la lista de efectos.

Exigir cero escrituras si se revocó primero, una si se confirmó antes,
cero duplicados después de reiniciar y rechazo de otra ruta, persona,
operación, orden o versión. Conservar la diferencia entre acuse y lectura
confirmatoria. La desconexión, el acuse equivocado, una respuesta perdida
o la falta de lectura independiente dejan el resultado indeterminado.
No reenviar una notificación incierta. Ante carrera real entre dos clientes
aceptar solo los dos órdenes serializables y guardar el orden observado.
No presentar este ensayo como integración de producción ni evaluación
por otra institución. El emisor y el operador del servidor son de confianza.
