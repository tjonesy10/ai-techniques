# X190: fixed cross-domain transfer of trained HiTab source-pair ranking to FinQA

[Protocol](../../docs/cross-domain-table-pair-transfer-protocol.md) · [registration](preregistration.json) · [pinned source](source-manifest.json). All four model weights reproduced exact X189 independent model-pickle hashes on pinned HiTab train only; no FinQA fit or tuning. Full FinQA test 1,147, reused for other earlier tasks but not this transfer. Flat table adapter with 1 leading row/column header, no hierarchy metadata, no prose or gold in candidate input. Unique coordinate target inferred only for supported single-step subtract/divide with two distinct values uniquely present in table, nonheader and gold table rows, table-only evidence. This is restricted inferred provenance, not direct annotated coordinates or final answer quality.

**3/5 gates; transfer superiority and selective coverage fail.** Boosted forced exact 17/63 (26.98%) vs best simple union 15/63 (23.81%), +3.17pp rather than +5pp. X189 within-domain 39/104 vs19/104; that large gain does not transfer. Both operands contained in top20 on 61/63, exact pair and op available59/63, yet only17 correct. Operand sets for joint boost and union both32/63. The intent classifier forces correct operation60/63 but thresholded gate accepts just3/63 (4.76% eligible) and25/1,084 other (2.31%); only24 actual proposals survive arithmetic, 3 eligible, 21 outside scope. Boost actual1/24 exact, LR 2/24. Selective boost1/1 correct, far below required coverage (1.59%), no evidence of calibrated reliability.

| Arm | Forced exact /63 | Operand set /63 | Accepted total (eligible) | Accepted exact | Precision |
|---|---:|---:|---:|---:|---:|
| joint_boost | 17 | 32 | 24 (3) | 1 | 4.17% |
| joint_lr | 7 | 17 | 24 (3) | 2 | 8.33% |
| tree_numeric | 13 | 27 | 24 (3) | 1 | 4.17% |
| tree_orientation | 10 | 27 | 24 (3) | 1 | 4.17% |
| union | 15 | 32 | 24 (3) | 1 | 4.17% |
| selective joint boost | — | — | 1 (1) | 1 | 100.00% |

Complete exclusion census: eligible63; unsupported program640, unsupported operand18, not table-only150, nonunique/absent270, not gold row3, same value3. All 1,084 excluded count as OTHER for capability scope, not invalid/unanswerable questions. 122,648 scored ordered pairs/11,005 numeric cells, 1,147 question receipts. Same 142D features and learned model size (208,778 B boosted, 5,604 B LR, 775,533 B intent, 2,916 B orientation). Train 17.781s, FinQA score 5.773s, total 25.125s/repeat 24.845s; peak RSS 683,324 KiB. Measure cheap baselines and model cost separately; no production or energy inference.

**Verification:** all model SHA-256 hashes equal X189 across both retrainings, byte-identical target receipts, 8,564 source formula checks (HiTab train and FinQA target), independent source value-to-cell mapping, candidate enumeration/rank/arithmetic replay and six corrupted controls. [Aggregate audit](audit.json) · [timing](timing.json) · [repeat timing](repeat-timing.json). Audit 1.468s, 248,832 KiB. Raw tables and per-question predictions stay local. Reproduce:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x190_run /path/to/hitab /path/to/finqa /tmp/x190-first
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x190_run /path/to/hitab /path/to/finqa /tmp/x190-repeat
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x190_audit /path/to/hitab /path/to/finqa /tmp/x190-first /tmp/x190-repeat /tmp/x190-audit.json
```

Implication: semantic bindings and intent calibration are domain-specific; candidate recall alone is not enough. Next use a separately authorized target train/dev split for adaptation and a holdout with documented prior inspection, evaluate a local cheap specialist independently. Do not tune X190 after seeing these outcomes. No power measurement.
