# X342: Two-call semantic stability with a substantive permutation control

[Frozen protocol](../../docs/choice-stability-protocol.md). 16 author OpenBookQA answerable questions disjoint from the 80 prior question IDs (including normalized question exclusion), three prompts each, both actual frozen local CPU backends. Added abstention and simple option permutation are compared by **original answer identity**, not the generated letter. Same underlying four substantive choices; augmented prompt inserts a fifth abstention option into permutation ordering. All 96 real forwards fit 1024 capacity. Native format failure and explicit epistemic hold are distinct. Two-call stability policies HOLD on any disagreement or invalid response. Every policy charges its own actual calls.

| Backend | Readout | Policy | Correct /16 | Wrong | Hold | Invalid | Originally correct discarded | Composite count | Case CPU s | CPU s/correct |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 | native | base | 5 | 11 | 0 | 0 | 0 | 11 | 73.39 | 14.68 |
| dory1 | native | perm | 6 | 10 | 0 | 0 | 4 | 10 | 70.75 | 11.79 |
| dory1 | native | aug | 3 | 10 | 2 | 1 | 4 | 11 | 76.38 | 25.46 |
| dory1 | native | stable_perm | 1 | 1 | 14 | 0 | 4 | 5 | 144.13 | 144.13 |
| dory1 | native | stable_aug | 1 | 1 | 14 | 0 | 4 | 5 | 149.76 | 149.76 |
| dory1 | native | stable_perm_aug | 3 | 8 | 5 | 0 | 3 | 11 | 147.12 | 49.04 |
| dory1 | restricted | base | 5 | 11 | 0 | 0 | 0 | 11 | 73.39 | 14.68 |
| dory1 | restricted | perm | 6 | 10 | 0 | 0 | 4 | 10 | 70.75 | 11.79 |
| dory1 | restricted | aug | 3 | 11 | 2 | 0 | 4 | 12 | 76.38 | 25.46 |
| dory1 | restricted | stable_perm | 1 | 1 | 14 | 0 | 4 | 5 | 144.13 | 144.13 |
| dory1 | restricted | stable_aug | 1 | 1 | 14 | 0 | 4 | 5 | 149.76 | 149.76 |
| dory1 | restricted | stable_perm_aug | 3 | 8 | 5 | 0 | 3 | 11 | 147.12 | 49.04 |
| inkling3 | native | base | 0 | 0 | 0 | 16 | 0 | 0 | 299.31 | n/a |
| inkling3 | native | perm | 0 | 0 | 0 | 16 | 0 | 0 | 325.00 | n/a |
| inkling3 | native | aug | 0 | 0 | 0 | 16 | 0 | 0 | 349.87 | n/a |
| inkling3 | native | stable_perm | 0 | 0 | 16 | 0 | 0 | 0 | 624.30 | n/a |
| inkling3 | native | stable_aug | 0 | 0 | 16 | 0 | 0 | 0 | 649.18 | n/a |
| inkling3 | native | stable_perm_aug | 0 | 0 | 16 | 0 | 0 | 0 | 674.87 | n/a |
| inkling3 | restricted | base | 6 | 10 | 0 | 0 | 0 | 10 | 299.31 | 49.88 |
| inkling3 | restricted | perm | 10 | 6 | 0 | 0 | 2 | 6 | 325.00 | 32.50 |
| inkling3 | restricted | aug | 8 | 7 | 1 | 0 | 3 | 8 | 349.87 | 43.73 |
| inkling3 | restricted | stable_perm | 4 | 0 | 12 | 0 | 2 | 2 | 624.30 | 156.08 |
| inkling3 | restricted | stable_aug | 3 | 0 | 13 | 0 | 3 | 3 | 649.18 | 216.39 |
| inkling3 | restricted | stable_perm_aug | 8 | 5 | 3 | 0 | 2 | 7 | 674.87 | 84.36 |

Restricted gates: dory1: 3/6 (keep_correct, minimum_correct, beat_permutation_composite); inkling3: 3/6 (keep_correct, minimum_correct, beat_permutation_composite). Composite count follows the frozen equal-penalty objective (wrong released + correctly answered original held/invalid); not conventional conditional selective risk. For perm+aug original is perm. Native conditional precision, prompts/tokens and actual cost retained in report; identical output logits feed native/restricted. No correct abstentions possible per author answerable dataset; this is not a general deferral benchmark. Need independent truth and case-specific validity for release.

Full processes including load and preflight:

- dory1: 41.90 elapsed s; 223.64 CPU s; 3,335,508 KiB peak RSS.
- inkling3: 184.32 elapsed s; 978.12 CPU s; 7,483,608 KiB peak RSS.

Score audit verifies all 500 main/additional source identities, 96 readouts, 192 choices and 480 max logits, all prompt hashes and actual token counts; altered copied scored row rejected. Small public lab-new subset, pretraining exposure unknown; no energy measurement or external action.

[Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
