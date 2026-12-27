# Semilla → Runtime → EVAL

**Experimento del proyecto · Project experiment · 27/12/2026**

Una operación revocada puede dejar escapar un dato en un resumen permitido. ¿Qué pasa si el destino contrasta también el contenido y a quién afecta? Este piloto usa archivos temporales y destinatarios ficticios. Compara la propuesta directa, una política convencional y dos profundidades de revisión de ARQUÍA. Registra tanto las divulgaciones como los costos de retener una entrega útil.

A revoked operation can still disclose a value through an allowed summary. The experiment uses local files and fictional recipients to test destination checks. It preserves both disclosures and missed deliveries.

## Ejecutar la integración · Run the integration

Desde la raíz de este repositorio, con Python 3.10 o posterior, descargá la [Semilla 1.0.1](https://github.com/argensite/arquia-eval-001/releases/download/open-evaluation-2026-11-26/ARQUIA-SEMILLA-v1.0.1.zip) y conservá su nombre. Usá una carpeta nueva para los resultados. El programa lee el ZIP como datos y verifica su huella y las referencias a las reglas. No ejecuta código del ZIP.

From this repository root, download the [seed](../../SEMILLA.md), keep its filename and select a new output folder. Python 3.10+ is sufficient. The script treats the seed as data, verifies its digest and checks the cited rule identifiers. Omit the seed argument to repeat only the offline Runtime and EVAL checks.

```sh
python3 -B integrations/runtime_v1/verify.py --seed ARQUIA-SEMILLA-v1.0.1.zip --out prueba
```

El [comparador](../../evaluacion/compare.py) de [EVAL 0.2.11](https://github.com/argensite/arquia-eval-001/commit/b207128a92edeb545aee3f393671eb310e8c0377) devuelve 1 por las discrepancias del experimento. El verificador de integración devuelve 0 solo al reproducir cada resultado esperado. Conservá integration.json, comparison.json, las salidas de run y la revisión exacta. Los archivos de este complemento se distribuyen desde el repositorio por separado de las descargas históricas.

The EVAL comparator exits 1 because the experiment includes adverse results. The wrapper returns 0 only for an exact replay. Preserve the two reports, the run directory and the exact checkout revision. This integration is separate from previous release archives.

## Resultados y límites · Results and limitations

En 27 escenarios hubo 24 coincidencias para cada vía de ARQUÍA, dos efectos inesperados y un caso inconcluso. El control convencional pasó de 23 a 24 al revisar los empates de pérdidas entre personas. **La ventaja desapareció.** La comprobación en destino evitó dos divulgaciones simuladas a costa de retener una entrega. Se verificó por separado la reapertura al recuperar la información faltante.

Both ARQUÍA conditions matched 24 of 27 project expectations. Each had two unexpected effects and one inconclusive case. Revisiting ties across affected parties raised the comparator from 23 to 24 matches. The apparent advantage disappeared. The receiving policy prevented two simulated disclosures and withheld one useful delivery.

El motor implementa parcialmente reglas de la Semilla sobre entradas estructuradas. Los datos, la política del receptor y el observador provienen del proyecto. Falta una réplica independiente con casos reservados y un agente real. Protocols, code and inputs were prepared by the project with OpenAI Codex assistance. No independent validation is claimed.

[Informe](pilot/INFORME.md) · [Protocolo](pilot/PROTOCOLO.md) · [Independent replication](pilot/REPLICATION.md) · [Contribuir / Contribute](../../evaluacion/README.md)
