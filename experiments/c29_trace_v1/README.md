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
