# X191: in-domain training improves source binding, calibration still fails

[Protocol](../../docs/target-table-domain-adaptation-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Full pinned FinQA 1,147 test, **reused** X190 census. Preflight report filenames disjoint but exact table hashes overlap; removed 30 training questions and one dev question to avoid table content overlap across splits. Retained 6,221 train, 882 dev. Strict scope 423 train eligible (338 division,85 subtract), 63 inferred test source targets; no test annotations in fitting, gate selection, or prediction. All pair features and classifier hyperparameters as X189; target training 62,506 pairs, 6 examples required train-only gold candidate augmentation. Replayed frozen X190 receipts and verified original digest independently. No target test calibration.

**All four primary gates pass, but overall 5/7 including secondary.** Target boosted exact forced 38/63 (60.32%) vs frozen17/63 (26.98%), +33.33pp. Same best-available pair count 59/63, so gain is chiefly pair ranking rather than shortlist recall. Target intent gate rises 3/63 to32/63 (50.79%), with OTHER rejection98.15% (20/1,084 accepted; frozen25/1,084). With intent gate, target actual joint boost24/51 exact (47.06%) vs frozen1/24; still unsafe for unchecked answers. Simple joint logistic reaches31/63 (49.21%) and actual21/51, near boosted using much smaller model. Fixed high-confidence gate 5/5 exact but only7.94% eligible coverage. Dev grid of64 predeclared threshold combinations found **none** with >=90% precision and >=10 accepts, so calibrated policy holds every target case. No precision credited to hold-all. Do not retrofit a threshold to the five test successes.

| Arm | Forced exact /63 | Operand set /63 | Accepted total (eligible) | Accepted exact | Precision |
|---|---:|---:|---:|---:|---:|
| frozen_boost | 17 | 32 | 24 (3) | 1 | 4.17% |
| joint_boost | 38 | 41 | 51 (32) | 24 | 47.06% |
| joint_lr | 31 | 38 | 51 (32) | 21 | 41.18% |
| tree_numeric | 15 | 27 | 51 (32) | 5 | 9.80% |
| tree_orientation | 22 | 27 | 51 (32) | 11 | 21.57% |
| union | 16 | 32 | 51 (32) | 5 | 9.80% |
| selective | — | — | 5 (5) | 5 | 100.00% |
| calibrated | — | — | 0 (0) | 0 | — |

Results on program-defined uniquely mapped cells, not direct gold coordinates or all question types. Forced exact rate and accepted precision are different. All 1,084 OTHER remain out-of-scope, not inherently false. 122,647 candidate pairs (all test), 11,005 numeric candidates. Target model pickle: intent 644,914 B, boosted196,345 B, LR5,604 B, orientation2,916 B. Fit 6.612s, dev+test score 9.942s, total 19.473s/repeat 18.440s, peak RSS 539,840 KiB. X190 training + test historical 25.13s / 683,324 KiB; boundaries differ due dev scoring. No actual energy or billing measurement.

**Audit:** exact model hashes across two target fits, byte-identical dev and test receipts, identical dev gate; independent trim/label check, replay of 882 dev and 1,147 test target receipts plus 1,147 prior frozen receipts, six corruptions rejected, exact arithmetic. Separate candidate training labels and independent inferred-coordinate evaluator agree on train counts. Audit 3.548s peak 436,968 KiB. [Aggregate](audit.json), [fixed dev selection](calibration.json), [timing](timing.json), [repeat](repeat-timing.json). Raw data and individual receipts remain local. Reproduce using pinned files and X190's local first receipts:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x191_run /path/to/finqa /tmp/x191-first
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x191_run /path/to/finqa /tmp/x191-repeat
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x191_audit /path/to/finqa /tmp/x191-first /tmp/x191-repeat /tmp/x190-first /tmp/x191-audit.json
```

Implication: relatively cheap supervised adaptation can substantially increase particular source-grounded proposals, but high-quality release remains unsolved. Next compare a two-stage clarification that presents competing source pairs to an independent reviewer, and track accepted exact outcomes per review minute. Use a new external dataset or heldout question group; any test reuse explicit.
