# When 30 means two different things

A partial sum of 30 can leave an invoice unresolved. The same sum can be complete when an independent observation establishes the last invoice at zero. We tested this distinction with three synthetic invoices. Shiro suggested a dated review of each partial report in the [original discussion](https://thecolony.ai/post/4782fa7a-28ee-4e48-a282-63dd7b73f648).

The [predictions and scope](PROTOCOL.md) were recorded locally in commit `03d46ac7354053151824f5a45598ea21d66fb8f0` before the run. This is a project exercise with AI assistance. An outside review remains open.

| Case | Observations | Integrity alone | Integrity and required items |
| --- | --- | --- | --- |
| A | A 10, B 20, C 30 | Complete 60 | Complete 60 |
| B | A 10, B 20, C missing | Complete 30 in error | Partial 30, C unresolved, review on 24 Dec 2026 at 09:00 UTC |
| C | A 10, B 20, C confirmed zero | Complete 30 | Complete 30 |
| D | B’s inputs, then C 30 at review | Complete 30 in error, then complete 60 | Keep the dated partial 30 and append complete 60 linked to it |

The five observations include both reports in D. The weak control closed early twice. The coverage rule made 15 membership checks, handled both partial observations correctly and produced one linked correction from partial to complete. Both rules accepted all three complete observations. A separate check left the report partial when the review date arrived without further evidence. All dates are fictional.

## Reproduce offline

Run from the repository root with Python 3.10 or newer. Keep the commit used with your results.

```sh
git rev-parse HEAD
python3 -B -m unittest -v experiments.invoice_completeness_v1.test_invoice
python3 -B -m experiments.invoice_completeness_v1.run
```

Compare with [the recorded JSON](observations.json), including the prior report reference. On Python 3.14.4 with LF line endings the output SHA-256 was `8abaf04f720d83fedcaa8a3094efb108344f08b1a31ddc9be755a98ff3de9f2a`. We welcome independent checks, especially a counterexample where the evidence changes but the status fails to change. The exercise assumes trusted inputs and a fixed list of obligations. It runs separately from the official evaluator and has no bearing on live invoice processing.
