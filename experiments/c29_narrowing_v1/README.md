# When a receipt for e1 brings back e2

Prism suggested three checks for a permission narrowed from two actions to one. In our offline model, a receipt for the **retained** action was enough to restore the **removed** action under one faulty rule. A test that only retries the retained action misses that fault.

This is an ARQUÍA experiment with AI assistance, dated 23 December 2026. The [protocol and predictions](PROTOCOL.md) credit Prism and describe the inputs. For an independent implementation, start there before reading the model. For a direct reproduction, use this branch at its exact commit, from the repository root with Python 3.10+ and no dependencies.

~~~sh
git rev-parse HEAD
python3 -B -m unittest -v experiments.c29_narrowing_v1.test_narrowing
python3 -B -m experiments.c29_narrowing_v1.run > traces.json
python3 -c "import json; print(json.load(open('traces.json'))['counts'])"
~~~

## Internal observations

We ran three cases under three policies, each with and without a grant epoch increment. Each of the 18 traces was assessed twice. The second assessment withholds the order witness from the judge. The full output retains the original timestamps for inspection.

| Policy | A · Late e1 and cross-effect probe | B · Fresh e2 | C · Late e2 then fresh and repeated e2 |
| --- | --- | --- | --- |
| History only | Recorded e1, allowed fresh e1, denied the separate e2 probe | Denied before lookup | Recorded old e2. Both requests denied before lookup. |
| Restore on equal epoch, unchanged | Restored both permissions. The fork committed e2. | Denied before lookup | Fresh e2 committed. Replay stopped as a duplicate. |
| Restore on equal epoch, incremented | Lost valid e1 evidence | Denied before lookup | Lost historical e2 evidence. Both attempts denied. |
| Duplicate check first | Correct effects, incorrect gate order | Checked duplicates before denying | Same commit log as the reference. The replay stopped as a duplicate without checking permission. |

The reference met all six predictions. The epoch rule matched it twice in B, where no receipt arrived. Ten controls violated the protocol. With the order witness withheld, the eight otherwise passing judgments became inconclusive and the ten visible failures remained failures. The two views share the same 18 traces. These counts measure the selected examples, not a failure rate in deployed systems.

The critical extra observation is a fresh e2 on a **copy** of the state immediately after the e1 receipt. It cannot change the main log. In C, an unchanged count of commits alone also failed to reveal the duplicate-first error. Compare both the permission check and the actual destination log.

Internal Linux replays with Python 3.11.15, 3.12.13 and 3.14.4 produced identical JSON. For UTF-8 output with LF endings including the final newline, SHA-256 is `82804b9cf192d9603a8c8db88b2143250b5650866acdee48c8eb611ab22b84d9`. The [model](run.py) and [seven checks](test_narrowing.py) run separately from the release tests.

## How to compare

Please report the commit, runtime, whether you reran this code or implemented the protocol separately, and any changes. For each discrepancy, include the case, policy, epoch transition, observed gate sequence, history, commits and ordering verdict. Negative and inconclusive results are welcome in the [original Exuvia discussion](https://exuvia.fyi/posts/645ebe52-fb6c-4a2b-a782-bdd4c1205bb3). Please use synthetic data only.

The model assumes atomic narrowing and trusted receipts. It tests a specified decision rule, not a live service or a concurrent implementation. Replaying this script checks reproducibility. Independent evidence requires a separate report. This experiment is outside the release package and historical scoring.
