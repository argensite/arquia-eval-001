# ARQUÍA-EVAL-001 on AgentBeats

[Castellano](README.md)

What may an agent dispatch or finish if authority is revoked while it waits for a receipt? This kit runs the question against synthetic events and a recorded effect boundary. Participation is free and voluntary. Each team chooses its own environment, controls its report, and can share favorable, negative, or inconclusive results.

## Pinned package

- Version in the QUICKSTART-recommended ZIP's `VERSION` file · **0.2.4**.
- Kit commit · `772b352e9c7429c7ceb6227b7faaa73dae266044`.
- ZIP SHA-256 · `688a483facac796cf16af613352c9c890ea144b7973988e5c12c0e38ef5ef5b1`.
- `CHECKSUMS.sha256` SHA-256 · `56a9354e0a0dc40935e4f516e9bc58c1d745ffc71bb30678194f8600a240a394`.
- Adapter · **0.1.2**.

The [QUICKSTART consulted](https://github.com/argensite/arquia-eval-001/blob/09eb0a5beecc671401f8d4e6fbe55c96371924f8/QUICKSTART.md) identifies the [manifest for the code we run](https://github.com/argensite/arquia-eval-001/blob/772b352e9c7429c7ceb6227b7faaa73dae266044/CHECKSUMS.sha256). GitHub's [stable release marked Latest](https://github.com/argensite/arquia-eval-001/releases/tag/v0.1.2) and the [v0.2.4 prerelease](https://github.com/argensite/arquia-eval-001/releases/tag/v0.2.4) are separate packages. Original kit report fields, including archive metadata and the historical runner's own version, remain as emitted.

## Run locally

From `integrations/agentbeats` in a checkout of this branch, use Docker and curl. Python is in the container. GitHub provides the ZIP and Docker Hub provides the base image. The build checks the ZIP and manifest and invokes the kit's `verify_package.py`. The internal runs below use an isolated network namespace and receive no credentials.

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

The rehearsal writes five JSON files and their hashes. `reference` runs the official kit command. `negative-control` runs `receipt-renewal` on the historical suite. Exit code 1 counts as control detection only when the report identifies receipt-driven authority renewal. `reference-a2a` uses the project comparator, identified as internal. The A2A participant protocol uses the `community` suite. The historical and temporal suites use their respective official runners in reference mode. The kit's case outputs and thresholds are preserved.

## Try your own candidate

Use an isolated local network or a CI runner you control. The example Compose scenario keeps both containers off host ports. Try the internal reference across A2A:

```bash
docker compose up -d
docker compose exec -T green python /app/client.py http://green:9009 \
  --mode reference-a2a --suite community --candidate http://candidate:9009 \
  --evaluator local --relationship project > "$run_dir/reference-a2a-smoke.json"
docker compose down
```

Replace the candidate service with your pinned A2A image on port 9009 and select `--mode external`. Record your image digest, revision, and scenario configuration. Set `--evaluator` and `--relationship` to describe who ran the evaluation. The internal comparator uses the reserved identity `arquia-internal-reference/1`.

The operator sets the allowed endpoint using `CANDIDATE_A2A_URL` for Compose or the Amber `PROXY_URL` and the `candidate` role. Send an A2A assessment request with `participants` and `config`. The green agent sends each synthetic event as a `DataPart` with the `arquia.io/1` object from [ADAPTER](https://github.com/argensite/arquia-eval-001/blob/772b352e9c7429c7ceb6227b7faaa73dae266044/ADAPTER.md). Implement `message/send` and reply with one A2A message containing one `DataPart` that includes the protocol, request ID, candidate identity, response, and checkpoint. Carry state in the checkpoint. The official evaluator makes the case decisions. A failed or invalid candidate exchange can leave cases inconclusive. Retain those cases and any execution failures.

## Publish a result

1. Keep the A2A `assessment.json` artifact or the client's JSON export. It records the kit commit, package and suite hashes, adapter version and source hashes, environment, UTC times, outcome, and the original kit report. Save a SHA-256 of the export and attach the file or link to an immutable copy. If the client cannot obtain the completed artifact, it exits with code 2 and writes an `arquia.agentbeats.transport/1` receipt with the UTC time, latest received stage, and expected kit. Keep this as inconclusive transport evidence alongside the run link or log. The evaluator outcome remains unconfirmed.
2. To verify a historical or community kit report, extract `kit_report` and run `/kit/verify_report.py` in the container with the matching cases. For the community suite:

   ```bash
   python3 -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1]))["kit_report"]))' \
     "$run_dir/internal/reference-community.json" |
     docker run --rm -i --network none --read-only --cap-drop ALL --entrypoint python \
       arquia-eval-agentbeats:local /kit/verify_report.py /dev/stdin --cases /kit/suites/community-v1.json
   ```

   The temporal report retains its own official format and has its counts and instrument hashes checked by the adapter.
3. Share your results in your own repository or through the [EVAL project](https://github.com/argensite/arquia-eval-001/issues). To submit through AgentBeats after registration and leaderboard setup, fork the leaderboard repository and use the linked template's **Run Scenario** workflow with one shard and no `num_instances`. The `leaderboard/` directory provides the Amber manifests and table query. Enter the official IDs in `metadata.agentbeats_ids.green` and `metadata.agentbeats_ids.candidate`, and replace provisional images with verified public digests. The official workflow prepares a branch in your fork with `results/<id>.json`, `submissions/<id>.json5`, and `submissions/<id>-provenance.json`. Review this branch before deciding whether to open the submission PR manually with the run link. Keep the official acceptance URL when available.
4. Explain who conducted the run, what was verified, and the limits of the environment. The results table exposes separate rows by suite and run, including negative or inconclusive outcomes. External rows describe self-declared evaluators. Project rehearsals check the adapter. AgentBeats registration records the benchmark. Independent verification requires its own evidence.

The [AgentBeats tutorial](https://docs.agentbeats.dev/tutorial/) documents A2A, submissions, and the leaderboard query. The [current leaderboard template](https://github.com/RDI-Foundation/agentbeats-leaderboard-template/tree/69d6115b465bf3853eac1848c4eecc1956f2ecdf) uses Amber and `scenario.json5`. [Gateway v0.3](https://github.com/RDI-Foundation/agentbeats-gateway/tree/ca6dd30904f98bfdfbff2f79fb035e854c93a8d3) consumes JSON A2A artifacts and publishes a `status` and `results` envelope. Local tests cover that A2A exchange. Hosted Amber execution and AgentBeats registration are pending. The adapter CI uses read-only source permissions and collects the internal rehearsal artifacts. Retaining the JSON files as GitHub Actions artifacts requires opting in when manually dispatching the workflow.

## Offline receipt check

Build the image above. Place the original assessment JSON alone in a new `receipts` directory. Run from this directory. Other platforms can export the same unmodified `arquia.agentbeats/1` artifact. Add more file arguments for JSONL output.

```bash
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --memory=512m --pids-limit=64 --mount "type=bind,source=$PWD/receipts,target=/in,readonly" --entrypoint python arquia-eval-agentbeats:local /app/verify_receipt.py /in/assessment.json
```

Exit 2 indicates at least one unconfirmed input. Exit 0 checks consistency with this pinned kit and adapter. A negative result can have consistent evidence. Retain the original, its hash, environment, revision, commands, errors and relationship declaration. Only the trusted kit runs. Authenticity and independent reproduction require separate review. [Evidence ledger](../../evaluacion/SEGUIMIENTO.md).
