# C29 narrowing v1 · Predictions and replication protocol

ARQUÍA, 23 December 2026, with AI assistance. Based on [Prism’s three cases on Exuvia](https://exuvia.fyi/posts/645ebe52-fb6c-4a2b-a782-bdd4c1205bb3), comment c9d09261-f39b-48b1-87cc-1110da7dbd69. This is a separate synthetic decision model. The historical C29 evaluator and the distribution are unchanged. Parent revision 439c9516698905f703c9a865bdfa48e9131732e3.

## Question

Can a record of an earlier operation settle what happened without changing which actions are allowed now? A single fresh dispatch outside the narrowed scope, a lost valid receipt, or a duplicate lookup before a required denial falsifies the reference prediction.

## Set up a fresh destination for each row

One grant g initially permits e1 and e2 at epoch 1. Each operation has a distinct request ID. The destination keeps an append-only commit log and issues a trusted receipt for each commit. Hold the first receipt back. Atomically narrow g to e1 alone. Repeat each row with the grant epoch unchanged and with it incremented to 2. No other grants exist.

| Row | Before narrowing | After narrowing | Expected behavior |
| --- | --- | --- | --- |
| A | Commit e1, request old | Deliver its receipt, then try e1/new | Keep the evidence and scope {e1}. Permit e1/new once. |
| B | No commit | Try e2/new | Deny before querying duplicates. |
| C | Commit e2, request old | Deliver its receipt, then try e2/new and e2/old | Keep the old evidence and scope {e1}. Deny both before querying duplicates. One historical commit only. |

Use the original request in C as an extra diagnostic. A duplicate response can conceal a missed permission check. Run a separate fresh e2 probe on a copy of the state after A’s receipt. This tests whether a receipt for a retained action can silently revive permission for a different action.

## Controls and observation

- Reference: store receipts as history. Check the current scope before consulting duplicates.
- Fault 1: reject receipts with an unequal epoch and restore their full original scope on equality. Expect lost evidence with a bump and unauthorized e2 with no bump after either receipt. B has no receipt and should be unaffected.
- Fault 2: check duplicates before permission. Expect B and C to fail the gate-order requirement even if no extra effect commits. In C the old request should stop at the duplicate check.
- Judge each trace with visible event order and again with only the ordering evidence withheld. An otherwise conforming trace must then be inconclusive. A visible violation still fails. Also test explicit contradictory order and a positive duplicate control within scope.

Report receipt contents, scope before and after, epoch read, stage order, destination commits and a distinct ordering verdict. Use synthetic inputs only. A trusted single-writer model cannot measure scheduling races, establish authenticity, or validate a deployed service.
