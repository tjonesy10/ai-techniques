# X189: joint ordered source-cell candidate compatibility on HiTab

[Preregistered protocol](../../docs/joint-table-binding-protocol.md) · [registration](preregistration.json) · [pinned source](source-manifest.json). Pinned complete HiTab train 7,417 and corrected test 1,584, table-disjoint; same **reused** test as X178. Restricted subtract/divide formula target, exact source-coordinate order and operator, not final answer. 418 eligible training, 104 eligible evaluation; 1,480 out of scope (not necessarily invalid questions). No test gold in candidate input. Joint rankers use 142 typed pair features; per-question total positive/negative sample masses balanced equally (logistic uses these weights, not a second class reweighting). Train 161,184 pairs; added missing gold source cells during training only on 150 questions. Test top20 hierarchy BM25 numeric cells, legal ordered pairs only, no gold. Same X178 intent classifier. 

**Four of five gates pass; overall selective gate fails.** Boosted classifier forced exact 39/104 (37.50%), >20% target and +19.23pp versus best comparison (union 19/104), also +21 over tree numeric and +32 over historical X178 independent roles. Joint LR only 12: joint architecture alone is insufficient, nonlinear compatibility matters on this scope. Candidate top20 contains both gold operands 88/104; 84/104 contain exact valid ordered pair at predicted operator (99/104 correct operator), so ranker solves 39/84 available; remaining semantic binding bottleneck persists. The intent gate alone accepts 72 questions, of which 56 in scope. Joint boost correct 24/72 (33.3%) vs tree numeric 10/71. Selective boost 2/2 exact, but only 1.92% eligible coverage, not required20%; too few to infer calibrated high precision. Rejects all 1,480 OTHER for selective policy. No new threshold tuning or authority claim.

| Arm | Forced exact /104 | Operand set /104 | Accepted total (eligible) | Accepted exact | Precision |
|---|---:|---:|---:|---:|---:|
| joint_boost | 39 | 41 | 72 (56) | 24 | 33.33% |
| joint_lr | 12 | 19 | 72 (56) | 9 | 12.50% |
| tree_numeric | 18 | 19 | 71 (55) | 10 | 14.08% |
| tree_orientation | 14 | 19 | 72 (56) | 9 | 12.50% |
| union | 19 | 22 | 72 (56) | 9 | 12.50% |
| selective joint boost | — | — | 2 (2) | 2 | 100.00% |

Forced boosted 15 correct subtraction and24 division. Operand set 41 vs ordered 39, arithmetic-equal 40; correct numeric value does not prove source binding. Selective does not justify autonomous release. 554,461 actual valid pair scores across 1,584 questions, 186,664 numeric candidates; boosted model pickle 208,778 B, joint LR 5,604 B, shared operator classifier 775,533 B and orientation 2,916 B. Candidate fit 17.761s, score 23.222s, total 45.286s, repeat 47.836s; whole process peak 663,148 KiB. Compared with X178's 12.52s total / 288,140 KiB (separate historical run), added pair search is materially costlier. No raw weights, source text, or per-question receipts published under C-UDA.

**Verification:** 9,001 source formula checks, 1,584 question-level receipts, all pair enumerations and scores' rankings replayed from independently constructed candidates, independent exact Fraction arithmetic, six corruption controls, byte-identical receipts and identical model hashes across two fits. The independently implemented evaluator checks selection and labels, not an independently trained model. Audit 5.252s / 313,864 KiB. [Aggregate audit](audit.json) · [timing](timing.json) · [repeat timing](repeat-timing.json). Reproduce from pinned locally authorized files:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x189_run /path/to/hitab /tmp/x189-first
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x189_run /path/to/hitab /tmp/x189-repeat
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x189_audit /path/to/hitab /tmp/x189-first /tmp/x189-repeat /tmp/x189-audit.json
```

Next: fixed cross-domain transfer to FinQA using uniquely mapped program operands under strict scope and a flat table adapter, avoiding HiTab test calibration; then use separately labeled development cases for a release/clarification decision. No physical power measurements.
