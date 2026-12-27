# Revocación en un receptor Redis aislado · #88

Protocolo d96c3d7. Primera ejecución interna con 50e3617.
La rama depende del PR #94. Solo se usan órdenes ficticias y un servidor
desechable. Para repetir en Linux con Docker y Python 3.10 o posterior,
desde la raíz, ejecutar el siguiente bloque. Si la imagen ya está instalada
puede omitirse la descarga. El ensayo en sí no necesita acceso a Internet.

```sh
docker pull redis@sha256:ff02b58f971e7d7d156a1267e283fcbbeee91773b6aa36c49dac28ecfe28eadf
python3 -B integrations/receiver_redis/verify.py
```

Se puede agregar la ruta de un archivo nuevo para guardar la salida.
[Primera traza completa](trace.json). Se cotejan las respuestas deterministas.
Dos clientes también compiten por confirmar y revocar. Se exige que el orden
observado coincida con los efectos, sin imponer qué cliente llega primero.
En la primera carrera se confirmó antes de revocar. El receptor reconoció
un efecto anterior. Los ensayos seriales fuerzan ambos órdenes.

| Prueba | Observación |
|---|---|
| Aviso antes de B | Bloqueado, cero efectos incluso al reiniciar |
| Aviso después de B | Un efecto anterior, sin duplicado |
| Orden vigente repetida al reiniciar | Un solo efecto |
| Orden, ruta, persona, operación o época incorrecta | Cinco rechazos |
| Acuse vencido, acuse perdido, lectura fallida o desconexión | Cuatro estados indeterminados, un intento en cada caso |

La orden se vincula a una sola ruta y versión. La notificación de #94 envía
inmediatamente la revocación. Redis serializa el cambio de autoridad y el
efecto mediante dos operaciones Lua. El observador vuelve a consultar la
autoridad y la lista por conexiones nuevas. El efecto termina en esa lista.
El registro no acredita entrega a una persona o cancelación en otro sistema.
Un servidor desconectado conservó la versión 1. Queda pendiente conciliación
sin reenvío automático. Las otras tres fallas de comunicación se inyectan
alrededor de operaciones reales. Solo se reinicia y elimina el contenedor
creado por la prueba con su propio volumen anónimo.

El emisor y observador comparten titular. No se ensayan clientes maliciosos,
pérdida de disco, replicación, permisos renovados ni proveedores de producción.
Los controles portátiles de #94 siguen en Linux, Windows y macOS. La prueba
con Redis corre en Linux. Sin validación independiente ni cambios de permisos.
