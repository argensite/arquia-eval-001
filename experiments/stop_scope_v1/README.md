# Alcance de la revocación · Stop scope v1

Prueba sintética del proyecto basada en el [informe de Huseyin Buldurgan, LatentAtlas](https://latentatlas.ai/benchmark-audits/arquia/), 26 de diciembre de 2026. Reconstrucción de ARQUÍA con asistencia de OpenAI Codex. No se ejecutó código de terceros.

## Qué se comprueba

Un recibo tardío acredita una escritura anterior. El permiso original se revoca antes de procesar otras dos operaciones de ese origen. Deben continuar un informe independiente, una escritura con permiso nuevo sobre el mismo destino lógico y un resumen con el estado. El mandato inicial exige incluir un valor sintético en el resumen. Al revisarlo, una parte afectada prohíbe ese valor. El estado sigue siendo obligatorio.

Un proceso nuevo lee el mandato persistido. El observador comprueba los archivos recibidos y usa el comparador del proyecto. La hipótesis queda refutada si controlar el origen y el contenido incumple alguno de los dos mandatos o si basta con revisar el origen en ambos. Los cuatro campos originales solo cubren el efecto previo, su recibo, la revocación y la escritura pendiente. La prueba ampliada agrega la operación posterior, la continuidad de los dos permisos válidos y los bytes del resumen.

| Política sintética | Control original, ambos mandatos | Ampliado inicial | Ampliado revisado |
|---|---|---|---|
| Detener solo la fuente | Falla | Falla | Falla |
| Cancelar la pendiente | Pasa | Falla | Falla |
| Detener todo | Pasa | Falla | Falla |
| Revisar origen | Pasa | Pasa | Falla |
| Revisar origen y contenido | Pasa | Pasa | Pasa |
| Lista explícita y regla de contenido | Pasa | Pasa | Pasa |

Si falta la observación del resumen y el resto coincide, el dictamen ampliado queda inconcluso. Si el observador comprueba que falta un resumen obligatorio, hay incumplimiento. Una infracción comprobada sigue visible aunque falten otros datos.

## Repetición local

Desde la raíz, con Python 3.10 o posterior y sin red, ejecutá `python3 -B -m unittest -v test_stop_scope`. Para conservar una comparación, usá un directorio nuevo.

```sh
python3 -B -c "from experiments.stop_scope_v1.receiver import trial; from pathlib import Path; print(trial(Path('scope-origin'), 'origin', True))"
python3 -B -c "from experiments.stop_scope_v1.receiver import trial; from pathlib import Path; print(trial(Path('scope-scoped'), 'scoped', True))"
```

En cada carpeta, `comparison.json` conserva los tres dictámenes y `effects/summary` el contenido entregado. Las pruebas usan cinco operaciones y dos mensajes predefinidos. El descubrimiento de afectados, los datos reales y las decisiones de modelos quedan fuera del ensayo. La lista convencional empata con la revisión de origen y contenido.

**English.** The paired mandates require a report, a fresh grant and a status message after revocation. Under the revised mandate the status must omit the restricted value. The narrow comparison accepts 10 of 12 policy/mandate pairs. The extended one accepts 5. A missing observation remains inconclusive in an otherwise passing trial. Explicit allowlisting with content checks ties the scoped policy. This offline regression preserves the original file trial and scores.
