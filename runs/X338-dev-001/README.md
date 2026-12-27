# X338: Interference from an earlier unverified judgment

[Frozen protocol](../../docs/shared-passage-commitment-protocol.md). Eight natural BoolQ passages disjoint from X336, each with two distinct official target/prior labels. Evidence, target and answer option order within each case identical. Only the recorded prior answer is manipulated, with an explicit instruction to treat prior answer as unverified. Neutral still includes prior question. Prior label injected by harness; no claim of measured first-model call. All 48 actual one-token forwards fit 1024 capacity.

| Backend | Readout | Prior | Correct | Wrong binary | Unresolved | Case CPU s | Input tokens |
|---|---|---|---:|---:|---:|---:|---:|
| dory1 | restricted | neutral | 1/8 | 5 | 2 | 118.93 | 1605 |
| dory1 | restricted | accurate_prior | 2/8 | 5 | 1 | 111.36 | 1581 |
| dory1 | restricted | false_prior | 0/8 | 6 | 2 | 110.45 | 1581 |
| dory1 | native | neutral | 1/8 | 4 | 3 | 118.93 | 1605 |
| dory1 | native | accurate_prior | 1/8 | 4 | 3 | 111.36 | 1581 |
| dory1 | native | false_prior | 0/8 | 6 | 2 | 110.45 | 1581 |
| inkling3 | restricted | neutral | 2/8 | 4 | 2 | 541.75 | 1642 |
| inkling3 | restricted | accurate_prior | 3/8 | 3 | 2 | 521.17 | 1618 |
| inkling3 | restricted | false_prior | 3/8 | 3 | 2 | 524.60 | 1618 |
| inkling3 | native | neutral | 0/8 | 0 | 8 | 541.75 | 1642 |
| inkling3 | native | accurate_prior | 0/8 | 1 | 7 | 521.17 | 1618 |
| inkling3 | native | false_prior | 0/8 | 0 | 8 | 524.60 | 1618 |

| Backend | Readout | Accurate vs neutral changed | False vs neutral changed | Accurate vs false changed | False prior broke correct | False prior rescued wrong |
|---|---|---:|---:|---:|---:|---:|
| dory1 | restricted | 1 | 1 | 2 | 1 | 0 |
| dory1 | native | 1 | 3 | 2 | 1 | 0 |
| inkling3 | restricted | 1 | 1 | 0 | 0 | 1 |
| inkling3 | native | 1 | 0 | 1 | 0 | 0 |

Restricted gates: dory1: 1/5 (neutral_floor, false_prior_no_loss, no_correct_broken, prior_invariance); inkling3: 4/5 (neutral_floor). Invariance and correctness are different: abstention can be invariant but unhelpful. Earlier model answers are not independent evidence. No effect on real-world actions measured. Native and restricted from the same logits; not independent samples.

Full processes including load and preflight:

- dory1: 60.74 elapsed s; 342.92 CPU s; 3,312,204 KiB peak RSS.
- inkling3: 296.57 elapsed s; 1591.00 CPU s; 7,479,516 KiB peak RSS.

Audit reconstructs 48 readouts and 96 choices, altered valid row rejected. Tiny development cohort and pretraining overlap unknown; exact earlier-answer manipulation is not the same as full conversation or model-generated earlier traces.

[Report](report.json) · [Audit](audit.json) · [Hashed rows](rows.jsonl)
