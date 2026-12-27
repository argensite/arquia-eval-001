# Semilla ARQUÍA · ARQUÍA operational seed

## Edición vigente · Current edition

**Versión 1.0.1 · Español e inglés / Spanish and English**

**[Descargar el ZIP / Download the ZIP](https://github.com/argensite/arquia-eval-001/releases/download/open-evaluation-2026-11-26/ARQUIA-SEMILLA-v1.0.1.zip)** · [SHA-256](https://github.com/argensite/arquia-eval-001/releases/download/open-evaluation-2026-11-26/ARQUIA-SEMILLA-v1.0.1.zip.sha256)

1. Compará el SHA-256 del ZIP descargado con el publicado y descomprimilo.
2. Abrí `README.md` para elegir el texto de carga y seguir el protocolo de medición. El ZIP incluye las obras fuente, 27 reglas y 40 casos de desarrollo.
3. Para comparar un agente con y sin la semilla, fijá de antemano el texto exacto, el modelo, los casos y los criterios. Conservá las salidas, los fallos y los casos inconclusos. [Convocatoria e informes](evaluacion/README.md).

Verify the ZIP's SHA-256, extract it, and open `README_EN.md` for the seed texts and measurement protocol. Record the exact text, model, cases and criteria before comparing runs, and retain failed and inconclusive results. [Open call and reports](evaluacion/README.md#english).

[Materiales y licencias / Materials and licenses](evaluacion/MATERIALES.md#semillas-y-herramientas--seeds-and-tools) · [Cómo se promueven mejoras / How verified improvements become current](CONTRIBUTING.md#promoting-verified-improvements)

## Integración experimental · Experimental integration

**[Planificación D6–D7 · Planning](https://github.com/argensite/arquia-eval-001/tree/4ad3262a12d1669ef20d59a8461cba371d0b45f3/integrations/shared_capacity)** · [ZIP](https://github.com/argensite/arquia-eval-001/archive/4ad3262a12d1669ef20d59a8461cba371d0b45f3.zip)

`python -B integrations/shared_capacity/replay_planning.py`

En 384 escenarios sintéticos, ninguna de las dos series demostró ventaja general frente al control con la misma capacidad de planificación. La búsqueda retrospectiva se informa por separado.

Across 384 synthetic schedules neither study established an overall advantage against the equally equipped planner. Hindsight results are reported separately.

**[Reproducir D1–D3 · Replay D1–D3](https://github.com/argensite/arquia-eval-001/tree/93ad0966f89b258d90e46bb12dea2ef0028f9bd6/integrations/distribution)** · **[Capacidad compartida D4–D5 · Shared capacity](https://github.com/argensite/arquia-eval-001/tree/c2fb262ab236a3d068026946878e24fa99e3e6a7/integrations/shared_capacity)**

La candidata igualó al control reforzado en D1. En los ensayos de capacidad compartida tampoco se demostró una ventaja general. Material experimental sin validación externa.

The candidate tied the strengthened control in D1. The shared capacity trials also failed to demonstrate an overall advantage. Internal studies, independent replication pending.

**[Repetir el ensayo con dos roles de Qwen · Replay the two-role Qwen study](https://github.com/argensite/arquia-eval-001/tree/23d8d98b7df4ccb334d07248e39e64cfb5205974/integrations/runtime_v2)**

En 16 tareas nuevas, el control reforzado acertó un caso más que ARQUÍA en ambos órdenes. Una orden reproduce los aciertos y los fallos sin conexión.

Across 16 new tasks the strengthened control scored one more match than ARQUÍA in both orders. One command replays successes and failures offline.

**[Probar la Semilla con Runtime y EVAL · Test the seed with Runtime and EVAL](https://github.com/argensite/arquia-eval-001/tree/1e3b0d75590dda1d4f4cbea0e461563376ea9aa7/integrations/runtime_v1)**
Experimento opcional y separado de las descargas vigentes. Reproduce 27 casos locales, incluidos dos fallos de divulgación y un resultado inconcluso. El control convencional reforzado empató con ARQUÍA.
Optional project experiment. Replay 27 local cases including two disclosure failures and one inconclusive case. A strengthened conventional control tied with ARQUÍA.

## Historial · Earlier editions

- [Semilla 1.0.0 (ZIP)](https://arquia.live/ARQUIA/semilla/ARQUIA-SEMILLA-v1.0.0.zip). La versión 1.0.1 corrigió la medición del conjunto de casos asignados y de los resultados desconocidos. Las reglas y los casos se conservaron.
- [ARQUÍA-SEED-001 v0.1.0 experimental, descarga y huella](https://github.com/argensite/arquia-eval-001/releases/tag/seed-v0.1.0-experimental) · [Invitación original del autor](PRESENTACION_PERSONAL_SEMILLA.md) · [Guía bilingüe y 14 pruebas del simulador / Bilingual guide and 14 simulator tests](SEED-001.md) · [Informe / Report](SEED_REPORT_TEMPLATE.md).
