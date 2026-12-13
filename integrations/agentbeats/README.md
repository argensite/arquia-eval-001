# ARQUÍA-EVAL-001 en AgentBeats

[English](README.en.md)

¿Cuándo puede un agente ejecutar o finalizar una acción si el permiso se revoca mientras espera un recibo? El kit permite reproducir ese problema con eventos sintéticos y un registro de efectos. La participación es gratuita y voluntaria. Cada equipo elige el entorno, conserva el control de su informe y puede publicar resultados favorables, negativos o inconclusos.

## Paquete fijado

- Versión en `VERSION` del ZIP recomendado por el QUICKSTART · **0.2.4**.
- Commit del paquete · `772b352e9c7429c7ceb6227b7faaa73dae266044`.
- SHA-256 del ZIP · `688a483facac796cf16af613352c9c890ea144b7973988e5c12c0e38ef5ef5b1`.
- SHA-256 de `CHECKSUMS.sha256` · `56a9354e0a0dc40935e4f516e9bc58c1d745ffc71bb30678194f8600a240a394`.
- Adaptador · **0.1.2**.

El [QUICKSTART consultado](https://github.com/argensite/arquia-eval-001/blob/09eb0a5beecc671401f8d4e6fbe55c96371924f8/QUICKSTART.md) enlaza el [manifiesto del código ejecutado](https://github.com/argensite/arquia-eval-001/blob/772b352e9c7429c7ceb6227b7faaa73dae266044/CHECKSUMS.sha256). El ZIP corresponde a ese commit. La [release estable marcada Latest](https://github.com/argensite/arquia-eval-001/releases/tag/v0.1.2) y la [prerrelease v0.2.4](https://github.com/argensite/arquia-eval-001/releases/tag/v0.2.4) son otros paquetes. Conservamos también los campos de identidad originales del informe del kit, incluso los metadatos internos históricos del ZIP y la versión propia del runner histórico.

## Reproducción con Docker

En un checkout de esta rama, desde `integrations/agentbeats`, necesitás Docker y curl. El contenedor incluye Python. GitHub aloja el ZIP y Docker Hub la imagen base. Las corridas internas de abajo quedan sin red y sin montajes de credenciales. El chequeo de construcción extrae sólo archivos del manifiesto y ejecuta `verify_package.py`.

```bash
curl --fail --location --max-time 120 -o kit.zip \
  https://codeload.github.com/argensite/arquia-eval-001/zip/772b352e9c7429c7ceb6227b7faaa73dae266044
printf '%s  %s\n' 688a483facac796cf16af613352c9c890ea144b7973988e5c12c0e38ef5ef5b1 kit.zip | sha256sum --check
docker build --network none --platform linux/amd64 -t arquia-eval-agentbeats:local .
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --memory=512m --pids-limit=64 --entrypoint python arquia-eval-agentbeats:local \
  -m unittest discover -s tests -v
mkdir -p evidence
run_dir="$(mktemp -d -p "$PWD/evidence" run-XXXXXXXX)"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --memory=512m --pids-limit=64 --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$run_dir,target=/evidence" \
  --entrypoint python arquia-eval-agentbeats:local /app/rehearse.py /evidence/internal
```

El ensayo genera cinco JSON con sus huellas. `reference` ejecuta el comando oficial del kit. `negative-control` ejecuta `receipt-renewal` sobre la suite histórica. El código de salida 1 corresponde a detección sólo cuando el informe confirma renovación de permiso por recibo. `reference-a2a` usa el comparador del proyecto etiquetado como interno. El protocolo externo A2A se aplica a la suite `community`; `historical` y `temporal` se ejecutan con sus respectivos runners oficiales en modo de referencia. Los umbrales y resultados por caso permanecen en el informe original.

## Evaluar un candidato propio

Usá una red separada en tu entorno o un ejecutor CI que controles. `compose.yaml` muestra dos contenedores sin puertos del host. Para ensayar la referencia interna por transporte A2A:

```bash
docker compose up -d
docker compose exec -T green python /app/client.py http://green:9009 \
  --mode reference-a2a --suite community --candidate http://candidate:9009 \
  --evaluator local --relationship project > "$run_dir/reference-a2a-smoke.json"
docker compose down
```

Para usar tu candidato, sustituí el contenedor `candidate` por tu imagen fijada, con puerto A2A 9009, y cambiá a `--mode external`. Declarar `--evaluator` y `--relationship` registra procedencia declarada. Conservá también la revisión y el digest de tu imagen y la configuración del escenario. El comparador interno devuelve la identidad reservada `arquia-internal-reference/1`.

El green agent toma el destino del escenario administrado por el operador. En una red local recibe `CANDIDATE_A2A_URL`. En Amber recibe `PROXY_URL` y usa el rol `candidate`. La solicitud A2A contiene `participants` y `config`. Para cada evento el candidato recibe un `DataPart` equivalente al objeto `arquia.io/1` de [ADAPTER](https://github.com/argensite/arquia-eval-001/blob/772b352e9c7429c7ceb6227b7faaa73dae266044/ADAPTER.md), con evento, contexto y checkpoint. Responde mediante `message/send` con un mensaje y un único `DataPart`, que devuelve ID, protocolo, identidad, respuesta y checkpoint. Usá el checkpoint como estado de la evaluación. El green transmite datos sintéticos, y el evaluador oficial conserva la decisión por caso. Una respuesta ausente o inválida puede dejar casos inconclusos. Guardá tanto esos casos como cualquier fallo anterior a la evaluación.

## Compartir resultados

1. Conservá el JSON `assessment.json` del artefacto A2A o el JSON producido por el cliente. Incluye revisión y huellas del kit y de la suite, versión y huellas del adaptador, entorno, fechas UTC, resultado e informe original. Conservá el SHA-256 del archivo exportado y adjuntalo, o enlazá una versión inmutable. Si no se recibe el artefacto completo, el cliente sale con código 2 y escribe un comprobante `arquia.agentbeats.transport/1` con fecha UTC, última etapa recibida y paquete esperado. Conservá ese comprobante como evidencia inconclusa de transporte junto con el enlace o log de la corrida. El resultado del evaluador queda por confirmar.
2. Para cotejar la suite histórica o comunitaria en el contenedor, extraé `kit_report` del artefacto y pasalo a `/kit/verify_report.py` con el archivo original de casos. Por ejemplo, para la suite comunitaria:

   ```bash
   python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["kit_report"]))' \
     "$run_dir/internal/reference-community.json" |
     docker run --rm -i --network none --read-only --cap-drop ALL --entrypoint python \
       arquia-eval-agentbeats:local /kit/verify_report.py /dev/stdin --cases /kit/suites/community-v1.json
   ```

   El informe temporal usa el formato de su runner. El adaptador comprueba sus hashes y cuentas sin convertirlo al formato histórico.
3. Publicá voluntariamente en tu repositorio o en la [convocatoria EVAL](https://github.com/argensite/arquia-eval-001/issues). Para AgentBeats, cuando la ficha y el repositorio de resultados estén habilitados, usá un fork del leaderboard y el workflow **Run Scenario** del template enlazado abajo con un solo shard y sin `num_instances`. `leaderboard/` prepara los tres manifiestos Amber y la consulta para esa tabla. Completá los IDs oficiales en `metadata.agentbeats_ids.green` y `metadata.agentbeats_ids.candidate`, y reemplazá las referencias de imagen provisionales por digests públicos comprobados. El workflow oficial prepara una rama en el fork con `results/<id>.json`, `submissions/<id>.json5` y `submissions/<id>-provenance.json`. Revisá esa rama y elegí si querés abrir el PR manual con el enlace a la corrida. Conservá la URL oficial de aceptación cuando exista.
4. Documentá quién hizo la corrida, qué se pudo verificar y los límites del entorno. La tabla conserva filas por suite y corrida, con resultados con su evidencia. Las filas externas son declaradas por sus equipos. La ficha registra el evaluador y los ensayos internos aportan pruebas del adaptador. Cada afirmación de independencia requiere evidencia adicional.

La [guía de AgentBeats](https://docs.agentbeats.dev/tutorial/) describe A2A, el flujo de publicación y la consulta. El [template actual](https://github.com/RDI-Foundation/agentbeats-leaderboard-template/tree/69d6115b465bf3853eac1848c4eecc1956f2ecdf) usa Amber y `scenario.json5`. El [gateway v0.3](https://github.com/RDI-Foundation/agentbeats-gateway/tree/ca6dd30904f98bfdfbff2f79fb035e854c93a8d3) recibe artefactos JSON por A2A y produce `status` y `results`. Las pruebas locales cubren ese intercambio A2A. La corrida alojada de Amber y la publicación de la ficha quedan pendientes. El workflow de CI del adaptador registra ensayos internos y se ejecuta con acceso de lectura al código. La retención de los JSON en GitHub Actions requiere una ejecución manual que active esa opción.

## Comprobación de los informes sin red

Con la imagen construida como arriba y un informe JSON por archivo en una carpeta nueva llamada `recibos`, ejecutá desde este directorio el siguiente comando. Solo el verificador del proyecto y el kit fijado se ejecutan. Para una entrada de otro sistema, exportá el objeto `arquia.agentbeats/1` completo sin convertir campos ni copiar credenciales.

```bash
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory=512m --pids-limit=64 --mount "type=bind,source=$PWD/recibos,target=/in,readonly" --entrypoint python arquia-eval-agentbeats:local /app/verify_receipt.py /in/assessment.json
```

Pasá más rutas como argumentos para verificar varias corridas. La salida JSONL conserva una línea por entrada. El código 2 indica al menos un informe sin confirmar. El código 0 solo acredita coherencia interna con esta revisión del kit y del adaptador. Conservá el informe original y su huella, el commit del candidato, el entorno, los comandos, los fallos y la declaración de relación con el proyecto. La autenticidad requiere contrastar la procedencia. La ejecución de un candidato externo requiere revisión y aislamiento separados. [Registro y criterios](../../evaluacion/SEGUIMIENTO.md).
