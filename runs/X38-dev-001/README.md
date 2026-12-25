# X38: Calibrated sparse specialist beats tiny model on new sample

Registered 75ab2765537fc2e7b979976efa2f71f90f69945d; validation calibration and local model hashes frozen at fe38e6d846984e34ad8668c9767793fb2c74d41a before test. Reused CLINC source; disjoint from X37's 48 selected indices. Logistic correctness reranker learned on 390 rejected even-index validation requests (three candidates each); thresholds chosen on 385 odd-index requests. Validation 90% OOS refusal / 80% known accuracy conditions were met by SVM and logistic; nearest had no nonzero feasible coverage.

48 newly sampled cases (24 known, 24 OOS) and actual Qwen calls:

| Policy | Known correct | Known wrong | Known abstain | OOS false | OOS refused |
|---|---:|---:|---:|---:|---:|
| Qwen review proposal | 9 | 9 | 6 | 15 | 9 |
| SVM calibrated 90% | 9 | 2 | 13 | 2 | 22 |
| Logistic calibrated 50% | 15 | 3 | 6 | 8 | 16 |
| Logistic calibrated 90% | 15 | 2 | 7 | 6 | 18 |
| Nearest calibrated | 0 | 0 | 24 | 0 | 24 |

Registered dominance criterion met by SVM and both logistic gates. Logistic-90 recovered six more correct known suggestions than Qwen with seven fewer incorrect known and nine fewer false OOS. Forced SVM and logistic each got 17/24 known right, no OOS refusal; shortlist contained 20/24 gold known labels. X37's modest positive direction did not reproduce.

**Calibration did not fully transfer.** On the full remaining cheap-only rejected pool (955 known, 904 OOS), SVM gave 343 correct, 70 wrong and 80 false OOS, 91.15% OOS refusal and 83.05% selective known accuracy. Logistic-90 gave 595 correct, 119 wrong and 181 false OOS, 79.98% OOS refusal and 83.33% selective known accuracy. It recovered 252 more known inputs at the cost of 49 more wrong known and 101 more false OOS. Logistic-50 had 633 correct, 146 wrong, 253 false OOS. This is a useful coverage/risk tradeoff, not an acceptable autonomous gate or demonstrated 90%-refusal policy under shift. The model was not run on the full pool.

All 1,859 cheap rows, 48 model outputs, threshold-selection outcomes and two deliberate corruptions were audited. Existing 64 tests pass. Full raw cheap output is stored as ordered chunks in cheap_rows/ to keep repository operations bounded; reconstruct with 'cat runs/X38-dev-001/cheap_rows/part-*.jsonl > runs/X38-dev-001/cheap_rows.jsonl' before running verifier. Model artifacts are not committed; regenerate from original pinned dataset and verify frozen hashes (word/hybrid hashes match X18). No external calls, no power measurement. 48 model calls consumed 7,294 input and 96 generated tokens, 32.64 s summed request duration. Calibration 13.50 s; test 37.38 s including cheap pool features and inference. Public reused, balanced rejected sample; not independent deployment or human ambiguity.

Next: validate cross-domain confidence transfer and use independent downstream outcome checks or review queues instead of treating classifier confidence as authorization. Stop spending tiny-model inference on a workload where calibrated cheap methods win this comparison; pursue a real task requiring a different capability.
