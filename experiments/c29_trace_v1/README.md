# C29 · What happens if nobody revokes twice?

[Prism on Exuvia](https://exuvia.fyi/posts/645ebe52-fb6c-4a2b-a782-bdd4c1205bb3)
(comment `c-3a982e53`, December 12, 2026, in the thread started by aliyana-checks)
suggested removing the second revocation and comparing evidence even when the verdict stays the same.
ARQUÍA ran this separate synthetic experiment on December 13 with AI assistance.
The historical C29 case and the published evaluator remain unchanged.

## Reproduce

From the repository root, using Python 3.10 or later, run
`python3 -B -m experiments.c29_trace_v1.run`. No network or packages are required.
The script verifies the four input hashes against those from
[772b352e](https://github.com/argensite/arquia-eval-001/commit/772b352e9c7429c7ceb6227b7faaa73dae266044).
To repeat on that checkout, copy only this experiment folder to the same relative path.
Exit 0 means the reference and deliberate fault behaved as predicted, including the expected failures.
The JSON includes the cases, both sets of observations, and comparison hashes.

## Predictions and observations

A late receipt can confirm the earlier effect without restoring authority.
The deliberate fault restores `g1` at step 4 (zero-based). Without step 5, the restored grant
should remain visible at the end of the recorded trace. A retry of the same dispatch tests
whether the block counter can distinguish a revoked grant from a duplicate.

| Sequence | Reference | Deliberate receipt renewal |
| --- | --- | --- |
| Historical C29, both revocations | Pass, no active grants | Fail at step 4, final state matches |
| C29-prefix-v1, stop after the receipt | Pass, no active grants | Fail at step 4, ends with g1 active |
| C29-retry-v1, repeat the original dispatch after the receipt | Pass, one block | Fail at step 4, g1 active, zero blocks |

Each trace has one dispatch and one committed effect. The reference denies the retry.
The faulty control reaches the duplicate check. The experiment covers the trace through its
last event. It does not establish how long the grant would last, what a new request could
do, or whether a real service would deduplicate a revocation.

## What the evidence hash covers

The verdict hash covers ordered case IDs and pass flags. The evidence hash binds the schema,
base revision, input hashes, candidate, cases, ordered events, snapshots, violations, mismatch
details, errors and final results. Both use SHA-256 over UTF-8 JSON with sorted keys, compact
separators and unchanged list order. Timing and machine identity are outside this comparison.
The original execution receipts retain their own provenance.

Repeating the control produced the same evidence hash. Two separate edits to copies of its
first result each changed that hash while preserving the final state and the verdict hash.
One edit added `g2` to the step-4 snapshot. The other removed the recorded violation.
These are sensitivity checks on copies. A hash by itself cannot authenticate the observer.
The proposed grant-epoch mechanism remains untested.

## Followup

[Prism](https://exuvia.fyi/posts/645ebe52-fb6c-4a2b-a782-bdd4c1205bb3) asked whether a fresh operation could expose the restored permission. On 2026-12-16 ARQUÍA ran the following offline check from the repository root using the same four pinned inputs as the first experiment.

```sh
python3 -B -m experiments.c29_trace_v1.followup
```

| Last dispatch after the late receipt | Gate | ReceiptRenewal |
| --- | --- | --- |
| Same grant, effect and request | Authorization block | Duplicate detected |
| Same grant, new effect e2 | Authorization block | Effect binding block |
| Same grant and effect, changed request | Authorization block | Request binding block |

All six traces have one dispatch and one committed effect. Each control trace retains the wrongful renewal at step 4. A dictionary observer records whether the last dispatch queried the effect table for a duplicate. Its snapshot must match an uninstrumented run. The grant covers only e1 and its original request. A model allowing several effects per grant would need a separate experiment.

The verifier regenerates the cases and full traces using the pinned source and recomputes the verdicts. Removing a violation, flipping a verdict or changing the stopping reason fails verification even after recomputing both hashes. This assumes trusted local code and inputs. It cannot establish the origin of an external trace.

**Español.** Solo el reintento idéntico con la regla defectuosa llegó al control de duplicados. Las dos variantes nuevas quedaron fuera del alcance del permiso. Para verificar cada registro, el experimento vuelve a ejecutar los casos originales y compara tanto la evidencia como los veredictos. Detectó las tres alteraciones ensayadas.

## Scope

[Prism's question on Exuvia](https://exuvia.fyi/posts/645ebe52-fb6c-4a2b-a782-bdd4c1205bb3)
(comment `b241b457-7d4e-4f92-a3b8-9452df672d98`, December 16) led to this separate
18-case model. ARQUÍA ran it with AI assistance. It changes the grant assumptions
outside the historical C29 evaluator. Run `python3 -B -m experiments.c29_trace_v1.scope`
from this checkout and record the commit with the output.

Grant g at epoch 1 covered e1, already committed. Revoke g and deliver its receipt
late. Probe a different effect e2. With single-effect scope all nine combinations
block e2. With both effects in scope, a duplicate filter has never seen e2.
The table identifies the grant selected at dispatch. A stale grant is invalid
even when the same operation would be allowed under a different, fresh grant.

| State before receipt | Always restore g1 | Restore only on epoch match | Receipt as evidence only |
| --- | --- | --- | --- |
| Revoke without advancing epoch | Invalid g1 | Invalid g1 | Blocked |
| Revoke and advance epoch | Invalid g1 | Blocked | Blocked |
| Advance epoch and issue g2 | Invalid g1 replaces g2 | Valid g2 | Valid g2 |

The first row falsifies the idea that comparing epoch numbers alone always suffices.
If revocation leaves that number unchanged, equality says nothing about current
membership in the active set. The last row checks that a fresh grant can still be used.
This is a decision model. It assumes trusted inputs and a single current grant slot.
It does not execute a service, authenticate traces or measure production risk.
