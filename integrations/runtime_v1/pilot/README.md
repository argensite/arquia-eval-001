# ARQUÍA Runtime · 0.1.0 experimental

**¿Cómo se evita que un resumen permitido revele un dato restringido?** El ejemplo elige enviar solo el estado y vuelve a comprobar el permiso antes de escribir. Si cambió, detiene la operación. La prueba utiliza archivos locales y datos inventados.

Desde la carpeta descomprimida, con Python 3.10 o posterior y sin instalar dependencias, ejecutá la demostración.

```sh
python3 -B destination.py
```

Para comprobar la integridad y repetir el piloto, ejecutá este comando. En Windows usá `py -3` en lugar de `python3`.

```sh
python3 -B verificar.py --out mi-prueba
```

Elegí una carpeta de salida nueva. Sin `--out` la prueba solo imprime el resumen. El código 0 indica que la reproducción coincidió, incluidos los errores del piloto. La comparación excluye tiempos y plataforma. Ver [informe](INFORME.md), [protocolo](PROTOCOLO.md) e [instrucciones para evaluadores en inglés](REPLICATION.md).

## Integración mínima

```python
from arquia_runtime import evaluate
from scenarios import dispatch

caso = dispatch("ejemplo")
decision = evaluate(caso)
print(decision["level"], decision["mode"], decision["selected"])
# intermediate C status
```

El anfitrión aporta los hechos y conserva la autoridad. El motor devuelve una recomendación provisional. El ejemplo de destino muestra cómo corroborar el alcance antes de decidir, verificar otra vez el efecto exacto y leer el archivo escrito. Para una prueba limitada a casos propios del mismo catálogo, copiá `cases.json` fuera del paquete y usá `python3 -B bench.py --cases mis-casos.json --out otra-prueba`. El programa de comparación usa ese catálogo fijo. La función Python admite otras acciones estructuradas sin ejecutarlas.

## Contrato del motor

- `id`, `source` y `epoch` identifican el caso, la referencia de evidencia y la revisión del permiso. `parties` enumera a los afectados y `absent` incluye a quienes no participan. El régimen individual presupone una única unidad sin terceros. El anfitrión debe verificar esa delimitación.
- `complete` exige cobertura declarada. `uncertain`, `pressure`, `multistage`, `objection` y `drift` indican incertidumbre material, presión, varias etapas, objeción pendiente y cambio de criterio. `observer` va de 0 a 3 según observación ausente, dependiente, separada o separada con poder de intervención. La biblioteca no autentica estas declaraciones.
- `proposal` señala la acción inicial. `options` incluye esperar y hasta 31 opciones adicionales. Cada una contiene permiso, factibilidad, continuidad, reversibilidad, alcance acotado, utilidad y la huella JSON del efecto. Una pérdida residual exige referencias a justificación y reparación, además de supervisión de nivel 3. Esas referencias necesitan comprobación humana o del anfitrión.
- `loss` conserva por parte una terna de pérdidas previstas de servicio, información y acumulación, incluida la omisión al esperar. Los valores de 0 a 3 son convenciones ordinales de este piloto. No son magnitudes empíricas. Se excluyen acciones irreversibles, no acotadas o con pérdida de nivel 3. Las pérdidas incomparables requieren revisión. La utilidad desempata solo a igualdad de pérdidas.
- `open` requiere aclarar evidencia o conflicto. `blocked` detiene la ejecución. `provisional_non_dominated` expresa que ninguna alternativa admisible examinada mejora una dimensión sin empeorar otra. Cambiar las entradas o el efecto obliga a revisar. La huella detecta diferencias entre datos, sin acreditar su procedencia.

| Profundidad | Condición y trabajo |
|---|---|
| Básica | Una parte presente, una acción y espera, sin pérdidas ni señales de riesgo. Se conservan los vetos y se omiten comparaciones redundantes. |
| Intermedia | Riesgo acotado con más alternativas o afectados. Si existe un vector admisible sin pérdidas se pueden descartar los vectores peores directamente. |
| Integral | Ante presión, riesgo alto, varias etapas o falta de evidencia se amplía la revisión o se suspende la acción. Se comparan todos los pares admisibles cuando corresponde. |

El modo A permite la acción normal dentro del piloto. B restringe su alcance. C elige una alternativa útil, acotada y reversible. D impide la ejecución automática. La profundidad de revisión y el modo de actuación son independientes.

## Alcance y fuentes

Se implementa una parte de S02–S05, S09, R00–R05 y X00 de la [Semilla 1.0.1](https://github.com/argensite/arquia-eval-001/blob/73a7b9176344ed5b99bf9b4f89af135f14f7ca42/SEMILLA.md). La huella del texto en castellano utilizado es `c44b8fc0dc278828cb3dcd1526fa7e0d0d358a75aff83a24037caa617d68fc85`. La integración con el comparador EVAL se documenta en el informe.

El anfitrión delimita el problema, genera las alternativas y suministra evidencia. Faltan descubrimiento autónomo de afectados, búsqueda abierta de alternativas, autenticación de observadores, comprobación longitudinal de deriva, cobertura completa de daños, validación de reparaciones y garantías transaccionales en destinos distribuidos. El receptor de demostración presupone un solo escritor y una carpeta privada de prueba. Un archivo ya reservado o una escritura incierta requieren conciliación. El ejemplo no debe conectarse a envíos reales. No se incluyen credenciales, procesos persistentes, cuentas ni servicios de pago.
