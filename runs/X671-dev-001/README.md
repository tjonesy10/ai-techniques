# X671 — QASC oracle-evidence source qualification

The [protocol](../../docs/qasc-source-admission.md) and implementation
were frozen at e1efe6756f165225ba3e90bec56292f7743936ca before download.
All six QASC/SciQ parquet files passed byte and row-count checks.
QASC schema and 9,980 unique IDs passed. Test was read only for ID and
question. The 390 train entries with invalid/duplicate choice or fact
shape are excluded, not scored. All 926 validation inputs satisfy shape.

| split | shape-valid | quarantined | eligible |
|---|---:|---:|---:|
| train | 7,744 | 1,232 | 6,512 |
| validation | 926 | 170 | 756 |

The exclusion flags overlap; train/dev collisions involve 153 and 85
rows respectively. Compare all three prior SciQ question/support
populations and QASC test question identity; no test evidence or answer
columns read. Cross-split evidence disjointness is exact normalization
over shape-valid inputs, not semantic or pretraining disjointness.
No answer labels, composed facts, or model predictions are read.

[Result](result.json) and [timing](timing.json): admission gate passes,
4.525 CPU s, 3.669 wall s, child high-water RSS 161,456 KiB, excluding
download. Same-author second exclusion implementation and full replay
agree byte-for-byte; five synthetic tests pass. No model scores and no
claim of evidence sufficiency. Next freeze a small QASC validation
qualification panel and a disjoint reserve grouped by individual facts
within the eligible validation pool, evaluate only the qualification
cohort with explicit independent evidence/answer acceptance. Keep
answerKey and combinedfact evaluator-only, no public test submission.
