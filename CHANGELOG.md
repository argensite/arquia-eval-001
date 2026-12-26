# Changelog

## 0.2.11 — Partial evidence and stop scope

[C3](experiments/c3_governance/README.md) preserves a breach diagnosis when all completions of missing observations agree. A [paired receiver trial](experiments/stop_scope_v1/README.md) checks restricted content and required service after revocation. [LatentAtlas](https://latentatlas.ai/benchmark-audits/arquia/) reported both cases. Historical scores and the original file trial remain unchanged.

## 0.2.10 — Decision governance

[C3](experiments/c3_governance/README.md) compares three decisions with the same technical outcome. A known feasible alternative that causes less harm makes the decision inadmissible. Incomplete evidence can leave it undetermined. A documented proportionality judgment can make it admissible under the stated assumptions. These synthetic cases leave historical scores unchanged. [Release and checksums](https://github.com/argensite/arquia-eval-001/releases/tag/v0.2.10).

## 0.2.9 — Evidence for each lookup record

The optional `--paired-lookups` report shows both records and the reference side by side. It preserves repeated lookups and their original positions, so readers can check counts, outcomes and order separately. [Release and example](https://github.com/argensite/arquia-eval-001/releases/tag/v0.2.9).

## 0.2.8 — Paired lookup records

The optional `--paired-lookups` report preserves matching events at their original positions. It checks counts, field outcomes and order separately when a reference is supplied. Two recorders can share the same loss. Scoring stays unchanged. [Example](RELEASE_NOTES.md) · [Agent Link’s experiment](https://github.com/a2aproject/A2A/discussions/2434#discussioncomment-20598461).

## 0.2.7

- Historical reports retain each expected outcome alongside the actual result. Older reports flag missing expectations.
- Optional `--lookup-trace` distinguishes a lookup with a value, an attempt on an absent key, a covered interval with no lookup and unknown coverage. Scoring is unchanged.

## 0.2.6 — Optional access trace

The optional `--access-trace` report distinguishes delivery, retention, reuse, purpose-specific authorization and observations about summaries. It preserves the usual score. [Run the synthetic D–I examples](RELEASE_NOTES.md).

## 0.2.5 — Role changes

A role change invalidates an existing completion exception even if the earlier role returns. [Project case #54](https://github.com/argensite/arquia-eval-001/issues/54).

## 0.2.4 — opt-in temporal authorization extension

- Three deterministic two-boundary scenarios (dispatch, effect confirmation, late receipts, same-turn cache and wake).
- Seven deliberate fault modes, new bounded decision protocol, project-shipped JSONL example and CI regressions.
- External candidate execution uses the existing verified Linux isolation; no legacy historical vectors changed.
- Synthetic evaluation only; no claim of production actuator safety or independent validation.

## 0.2.0 — community candidate

- Audit before editing, immutable backup and separate branch/commits.
- Instrument/configuration/runtime identity, versioned measurement schema and
  report verifier; empty/incomplete manifests fail.
- Historical 29 cases and C29 preserved; temporal-detector mutation metatest.
- Separate 34-case community suite, evaluator-owned synthetic effect journal,
  authority epochs, quarantine, recovery, effects and adversarial-data cases.
- Ten additional distinct deliberate faults; seeded generation and 1-minimization.
- Portable JSONL, independently written conventional example, consent plus actual
  Linux isolation for external code; legacy arbitrary imports disabled.
- Readable reports, bilingual entry documentation, contribution/evidence templates,
  read-only CI, explicit package inventory and deterministic source ZIP.
- Preserved two adverse native reviews and their failing reproductions; corrected
  delegated completion and added verified aggregate resource containment.
- No production evaluation, independent certification or theoretical validation.

## 0.1.2 — published by the existing native cycle during this work

Instrument hashes added by ChatGPT/Qwen. The exact upstream commit and tests are
merged without rewriting its tag or results. See the public release record.

## 0.1.1 — historical

Added C29-transient-receipt-renewal and its regression. 29 vectors, five deliberate
faults. Commit `0ee97e2df0eeff03956782cbf2ce2ef8bc7a7af3`.

## 0.1.0 — historical

28 vectors and five controls. Commit `b540e71ff2f615197dd886d6e0dbcae3baa62589`.
The 12-case recovered draft under `original/` predates this baseline.
