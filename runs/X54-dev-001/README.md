# X54 hard-budget specialist allocation

Registered cec4a589ed6ac533258e10e9ed959536a3fe3f39; allocator, X53 reproduced weight/dev hashes and all decision code frozen in f8fbf7ec772097fcdcd6c672f616163ba9a7a865 before selection or target scoring. Same original AG News train source as X53, 8192 unused rows, stratified 2048 per class with exact normalized duplicates excluded against original fit/dev and each other. Source train SHA fc508d6d9868594e3da960a8cfeb63ab5a4746598b93428c224397080c1f52ee. No official test loaded. Correlated clean and artificial typo variants, 32 fixed 256-row batches per mix. Each policy gets exactly 64 or 128 rich calls per batch. Actual partial inference includes cheap scoring, ranking, and rich features/scoring for selected texts, three order-rotated repeats. Oracle uses target labels only for retrospective upper bound, never for routes.

| Mix | Policy | Correct / 8,192 | Helpful | Harmful | Rich calls | Median seconds |
|---|---|---:|---:|---:|---:|---:|
| clean | cheap | 7337 | 0 | 0 | 0 | 0.117 |
| clean | rich | 7383 | 189 | 143 | 8192 | 1.599 |
| clean | random-64 | 7347 | 45 | 35 | 2048 | 0.519 |
| clean | margin-64 | 7386 | 186 | 137 | 2048 | 0.518 |
| clean | bin-64 | 7330 | 58 | 65 | 2048 | 0.507 |
| clean | classbin-64 | 7351 | 87 | 73 | 2048 | 0.495 |
| clean | oracle-64 | 7526 | 189 | 0 | 2048 | — |
| clean | random-128 | 7350 | 89 | 76 | 4096 | 0.868 |
| clean | margin-128 | 7383 | 189 | 143 | 4096 | 0.926 |
| clean | bin-128 | 7378 | 181 | 140 | 4096 | 0.931 |
| clean | classbin-128 | 7352 | 89 | 74 | 4096 | 0.940 |
| clean | oracle-128 | 7526 | 189 | 0 | 4096 | — |
| typo | cheap | 7248 | 0 | 0 | 0 | 0.110 |
| typo | rich | 7312 | 232 | 168 | 8192 | 1.551 |
| typo | random-64 | 7258 | 56 | 46 | 2048 | 0.492 |
| typo | margin-64 | 7315 | 226 | 159 | 2048 | 0.475 |
| typo | bin-64 | 7252 | 80 | 76 | 2048 | 0.491 |
| typo | classbin-64 | 7291 | 116 | 73 | 2048 | 0.493 |
| typo | oracle-64 | 7480 | 232 | 0 | 2048 | — |
| typo | random-128 | 7279 | 112 | 81 | 4096 | 0.866 |
| typo | margin-128 | 7312 | 232 | 168 | 4096 | 0.850 |
| typo | bin-128 | 7266 | 121 | 103 | 4096 | 0.867 |
| typo | classbin-128 | 7292 | 117 | 73 | 4096 | 0.884 |
| typo | oracle-128 | 7480 | 232 | 0 | 4096 | — |


**Registered learned-policy hypothesis fails.** At 25% budget, simple low-margin rank wins against both learned allocators and matched random on both mixes. Clean 7386 vs rich 7383, 75% fewer rich calls, median 0.5184 vs 1.5986s (67.6% less); typo 7315 vs 7312, 0.4748 vs 1.5515s (69.4% less). At 50% budget margin equals rich counts; adding more computation can lose accuracy when richer model is not uniformly stronger. Learned class-bin and pooled bin both fail the predeclared quality criteria, despite using the same budget. At 25%, bin even hurts clean vs always cheap by seven. The dev source contained just three net extra correct predictions from rich among 2000; its sparse conditional estimates transfer poorly. This is a plausible explanation, not a tested causal result. The oracle has 7526 and 7480 correct, indicating an unrealized allocation opportunity of 140 and 165 above the best deployment policy. Perfect oracle not achievable without labels. Fixed batch lookahead and equal call-count cost are assumptions; not streaming selection or a wall-power result.

Independent audit reconstructed source split and labels, re-derived calibration table, rechecked every row's batch allocation, counts and class totals (196,608 policy-decisions over 16,384 correlated rows), rejected seven deliberate corruptions (labels, masks, totals, table). The model evaluator compared actual partial path versus all-model predictions. Restored all three raw archives byte-for-byte and reran independent audit; source text and weights not committed. Reproduction: fetch X53 pinned train parquet as described in [X53](../X53-heldout-001/README.md); set one BLAS/OpenMP thread; run X53 train, then `python3 benchmarks/budget_allocation/evaluate.py freeze TRAIN OUT`, `... run TRAIN OUT`, and `python3 benchmarks/budget_allocation/verify.py TRAIN OUT`. Alternatively `python3 benchmarks/budget_allocation/restore_receipts.py runs/X54-dev-001 OUT` and verify archived receipts without inference. Python 3.12, sklearn 1.8.0, pyarrow 25.0.1. X53 setup repeated (0.465s cheap, 6.215s rich; 641,787 B and 9,330,009 B). No full cost, energy or semantic/action authorization claim.

Next: independent harder task with a different source and decision in a larger system; require hard budgets and compare simple margin rank, not only unconstrained fixed threshold. Train allocator on more independent evidence before more complex policies.
