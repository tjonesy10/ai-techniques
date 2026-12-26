# X331: Observation cards — partial, stopped at context failure

[Frozen protocol](../../docs/tau-retail-observation-card-protocol.md). **Aborted complete comparison:** Dory completed 24 actual forwards. Inkling failed before the first readout, return code 7, 'corrupt output buffer' with zero outputs. Tokenizer-only follow-up found first prompt 526 tokens and four of 24 above the 512-token context, maximum 573. The byte limit was inadequate. Preserve this failure and preflight per-backend token count before retrying. No input text is archived.

| Dory arm/readout | Correct | Wrong product | Invalid | Input tokens | Case CPU s |
|---|---:|---:|---:|---:|---:|
| full_native | 0/12 | 5 | 5 | 4003 | 284.15 |
| full_restricted | 4/12 | 6 | 0 | 4003 | 284.15 |
| card_native | 2/12 | 4 | 4 | 2667 | 187.35 |
| card_restricted | 4/12 | 6 | 0 | 2667 | 187.35 |
| selective_native | 2/12 | 4 | 4 | 2900 | 205.29 |
| selective_restricted | 4/12 | 6 | 0 | 2900 | 205.29 |

The compact card saved 33.4% of input tokens and 34.1% of case CPU, but restricted correctness remained 4/12 with six wrong products; cheap lexical rule 9/12, coverage only 7/12. Five of six Dory gates passed, but the cheap comparator wins. Selective costs are counterfactual reuse of actual paired readouts. Dory process 473.58 CPU s, 82.60 wall s, 3,314,852 KiB peak RSS. Failed Inkling process 126.05 CPU s, 23.82 wall s, 7,677,828 KiB.

Partial re-score uses the frozen module with BACKENDS=('dory1',), audits 24 readouts/48 decisions, rejects copied corrupt choice. The diagnostic tokenizer counts are archived separately; no new forward or unverified Inkling result. Small development sample and annotated read proxy, not task completion.

[Report](report.json) · [Audit](audit.json) · [Token-count diagnostic](inkling-token-counts.tsv) · [Failed process receipt](inkling3.receipt.json)
