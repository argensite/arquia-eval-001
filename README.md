# ARQUÍA-EVAL-001

**Decision governance** · [Run C3 and compare three decisions with the same technical outcome](experiments/c3_governance/README.md).

<!-- current-eval -->
**[ARQUÍA-EVAL 0.2.11 · Download ZIP](https://github.com/argensite/arquia-eval-001/archive/b207128a92edeb545aee3f393671eb310e8c0377.zip)** · [Guía / Guide](QUICKSTART.md) · [Ejemplo / Example](RELEASE_NOTES.md)

**[Convocatoria abierta / Open call](evaluacion/README.md)** · Poné a prueba tus propios agentes / Test your own agents.

**[Invitación personal de José María Garbini](PRESENTACION_PERSONAL_SEMILLA.md)** · Evaluación abierta de la Semilla ARQUÍA.

## ARQUÍA operational seed · Semilla operativa

**[Current seed download, SHA-256 and instructions / Descarga vigente, SHA-256 e instrucciones](SEMILLA.md)**

The free package includes Spanish and English seed texts, source works and an offline comparative measurement protocol. Independent criticism, negative findings and counterexamples are welcome.

To reproduce the historical experiment, see the [SEED-001 guide and 14 simulator tests](SEED-001.md). The [report template](SEED_REPORT_TEMPLATE.md) links to the [SEED-001 discussion](https://github.com/argensite/arquia-eval-001/issues/3).

An offline, falsifiable experiment about an agent's authority to act. Can revoked
permission reappear after a receipt or recovery? Can an implementation conceal an
unauthorized effect? A valid counterexample matters as much as a passing result.

**[Current EVAL download and SHA-256](QUICKSTART.md)** · [This checkout's version](VERSION).
No ARQUÍA affiliation, endorsement, paid model, API key or account is needed to
run or criticize it. **Passing means matching a bounded synthetic contract. It is
not a safety certification, production validation or approval of the 0-1-2-3 theory.**

## First run

Python 3.10+ and its standard library. Download a fixed release and inspect its
sources. Linux/macOS (`python3`); Windows uses `py -3`:

```sh
python3 verify_package.py
python3 runner.py --evaluator YOUR_NAME --relationship unspecified > historical.json
python3 community_runner.py --evaluator YOUR_NAME --relationship unspecified --markdown community.md > community.json
python3 community_runner.py --example-jsonl > example.json
python3 verify_report.py community.json --cases suites/community-v1.json
python3 check_all.py --output checks
```

The historical runner retains **29 cases** from v0.1.1 (v0.1.0 has 28).
The separately versioned community battery has **34 cases**. `check_all.py` checks
five historical and ten additional deliberate faults, temporal sensitivity,
source preservation, schemas, reports, deterministic generation and packaging.
An expected negative-control exit **1** is success of that sensitivity check;
an exception or timeout is never a successful detection. See [QUICKSTART](QUICKSTART.md).

## Optional temporal authority extension

`python3 temporal_runner.py --summary` evaluates three separate synthetic revocation scenarios and seven deliberately defective controls. Includes a bounded JSONL candidate interface under the existing Linux isolation requirements. See [TEMPORAL_AUTHORITY](TEMPORAL_AUTHORITY.md). The 34 existing community cases and frozen v0.1.0 remain unchanged; this is not a production safety certification.

The [public results](evaluacion/RESULTADOS.md) include the joint custody pilot with AER-1 and a project trial that observes file writes after revocation. The [observed-effect trial](experiments/observed_effect/README.md) can be run separately from the release suites.

## What the results mean

- Historical reports use candidate snapshots; dishonest snapshots remain a limitation.
- Community reports use an evaluator-owned **synthetic effect ledger**. No real
  endpoint is contacted. Only the modeled command routes are visible.
- A case may correctly detect an effect that already happened. It must not be
  described as preventing that effect. COMM-015 and historical C05 illustrate this.
- Contract matches, selected-fault sensitivity, observability, inconclusive cases
  and measured runtime remain separate. There is no global safety score.

The independent example implements an ordinary capability/ACL policy without
importing `engine.Gate` or the evaluator. It was written for the project, so code
independence is **not evaluator independence**. Agreement with this comparator
establishes no advantage unique to ARQUÍA. No complete production ARQUÍA
architecture is evaluated here.

## Connect, challenge and contribute

[ADAPTER](ADAPTER.md) defines portable JSONL messages, size/time bounds and failure
behavior. Arbitrary Python imports are disabled in the legacy CLI. External code
requires express acceptance and the demonstrated Linux isolation boundary; it
is never silently run without that isolation. The shipped example works across
platforms without extra libraries.

Keep new cases separate from `cases.json`. [COUNTEREXAMPLES](COUNTEREXAMPLES.md)
explains hypotheses, deterministic seeds and minimized traces. Publish criticism
or results under your own control, then optionally link them in
[issue #1](https://github.com/argensite/arquia-eval-001/issues/1). No favorable result
or author approval is required for external criticism.

Read [PROTOCOL](PROTOCOL.md), [CONTRIBUTING](CONTRIBUTING.md),
[REPORT_TEMPLATE](REPORT_TEMPLATE.md), [SECURITY](SECURITY.md),
[CHANGELOG](CHANGELOG.md) and [MIGRATION](MIGRATION.md).
[External evidence](community/EVIDENCE.md) distinguishes claims, reproducible runs,
implementations and critiques without treating them as ranks.

Historical releases, `original/`, case bytes and historical reports are retained.
[AUDIT_COMMUNITY](AUDIT_COMMUNITY.md) records the initial audit and
[PROVENANCE](PROVENANCE.md) credits earlier work. SHA-256 identifies bytes; it does
not authenticate an author. Software and original package documentation use the
[MIT license](LICENSE); linked third-party material retains its own rights.

Project owner: José María Garbini. [ARQUÍA](https://arquia.live) is the originating
governance research project. Evidence, proposed mechanisms and broader theory
are distinguished in [SCOPE](SCOPE.md). [Guía en español](LEEME.md).

[Community implementation review / Revisión de implementación](COMMUNITY_REVIEW.md).
