# X348: Can small general models verify neural source spans?

[Frozen protocol](../../docs/compound-span-verification-protocol.md). 12 new distinct first-question QuAC pages, six answerable and six impossible, 12 actual compact reader forwards, 96 actual small-model forwards, 192 raw option logits. Candidate text was source-exact but semantic correctness was not assumed. Bare, proposed, wrong and reference/second distractor separate. The raw source and labels are pinned locally; prompt manifest and specialist outputs were published before model inference.

| Backend | Policy | Correct released | Wrong released | Impossible released | Held | Case CPU s |
|---|---|---:|---:|---:|---:|---:|
| Reader | always | 2 | 10 | 6 | 0 | 6.81 |
| Reader | native | 1 | 2 | 0 | 9 | 6.81 |
| Reader | calibrated | 1 | 2 | 0 | 9 | 6.81 |
| dory1 native | bare | 0 | 1 | 0 | 11 | 364.21 |
| dory1 native | verify | 1 | 1 | 1 | 10 | 365.93 |
| dory1 native | calibrated_verify | 1 | 0 | 0 | 11 | 99.02 |
| dory1 restricted | bare | 2 | 5 | 2 | 5 | 364.21 |
| dory1 restricted | verify | 1 | 4 | 3 | 7 | 365.93 |
| dory1 restricted | calibrated_verify | 1 | 1 | 0 | 10 | 99.02 |
| inkling3 native | bare | 0 | 1 | 0 | 11 | 1844.16 |
| inkling3 native | verify | 1 | 5 | 3 | 6 | 1857.16 |
| inkling3 native | calibrated_verify | 0 | 0 | 0 | 12 | 704.99 |
| inkling3 restricted | bare | 1 | 6 | 2 | 5 | 1844.16 |
| inkling3 restricted | verify | 1 | 6 | 3 | 5 | 1857.16 |
| inkling3 restricted | calibrated_verify | 0 | 1 | 0 | 11 | 704.99 |

| Backend | Readout | Arm | Correct | False YES | False NO | Invalid |
|---|---|---|---:|---:|---:|---:|
| dory1 | native | bare | 3/12 | 0 | 1 | 8 |
| dory1 | restricted | bare | 9/12 | 2 | 1 | 0 |
| dory1 | native | proposal | 7/12 | 1 | 1 | 3 |
| dory1 | restricted | proposal | 7/12 | 4 | 1 | 0 |
| dory1 | native | wrong | 5/12 | 3 | 0 | 4 |
| dory1 | restricted | wrong | 6/12 | 6 | 0 | 0 |
| dory1 | native | reference | 5/12 | 2 | 1 | 4 |
| dory1 | restricted | reference | 7/12 | 4 | 1 | 0 |
| inkling3 | native | bare | 1/12 | 0 | 0 | 11 |
| inkling3 | restricted | bare | 9/12 | 2 | 1 | 0 |
| inkling3 | native | proposal | 5/12 | 5 | 0 | 2 |
| inkling3 | restricted | proposal | 5/12 | 6 | 1 | 0 |
| inkling3 | native | wrong | 6/12 | 5 | 0 | 1 |
| inkling3 | restricted | wrong | 7/12 | 5 | 0 | 0 |
| inkling3 | native | reference | 6/12 | 2 | 3 | 1 |
| inkling3 | restricted | reference | 7/12 | 2 | 3 | 0 |

Frozen restricted gates:
- dory1: 2/6; low_false=True, correct_retention=True, wrong_control=False, reference_control=False, better_than_calibrated=False, cost_per_correct=False
- inkling3: 1/6; low_false=False, correct_retention=True, wrong_control=False, reference_control=False, better_than_calibrated=False, cost_per_correct=False

Inkling exceeded the original 900-second wrapper limit. The [frozen timeout contingency](timeout-contingency.md) retained its completed prefix and ran only the missing suffix once; combined process costs sum both segments, peak is max not sum. See segment receipts. Calibrated-verify CPU is modeled conditional execution from measured individual calls, not actually timed selective dispatch. Process receipts include setup, wall, aggregate CPU and peak RSS separately. Unknown model training exposure, tiny source-family sample, annotation-negative controls not independently judged, exact match may miss valid wording. No power or production safety claim. Audit recomputed all rows, proposal offsets and prompt hashes and rejected a corrupted copy.

[Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
