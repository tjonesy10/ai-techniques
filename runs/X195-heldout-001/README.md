# X195: grouped target adaptation (negative rank gain, partial calibration improvement)

## Decision

**Do not adopt target-specific rich LR as a general solution.** Despite training only on disjoint table/body/paraphrase/question components, its forced ranking did not beat either the frozen source model or fixed axis by the registered five points. Fold-local calibration improves conservative precision compared with the source-fixed policy, but still misses 90%, and three of five folds qualify no gate. Retain cheap lexical proposal plus independent evidence confirmation; test richer semantic binding on a fresh source rather than tuning this census.

These are the same 515 AIT-QA questions examined in X193–194, 440 uniquely inferred reference cells, not a new untouched benchmark. The architecture and protocol have been informed by earlier aggregate results. No individual test-fold labels in that fold's training or calibration, but group separation does not mean independent airlines or report wording.

## All forced outcomes

| Arm | unique @1 (/440) | @3 | @5 | answer @1 (/515) | top1 evidence bytes |
|---|---:|---:|---:|---:|---:|
| axis | 243 | 328 | 356 | 274 | 32,650 |
| source_rich | 248 | 333 | 353 | 283 | 31,492 |
| target_axis | 246 | 324 | 354 | 281 | 31,727 |
| target_rich | 244 | 324 | 354 | 275 | 31,716 |

## Selective outcomes

| Arm | released | exact | precision | unique coverage | answer match among released |
|---|---:|---:|---:|---:|---:|
| source_fixed | 145 | 115 | 79.31% | 26.14% | 122/145 |
| source_rich | 131 | 107 | 81.68% | 24.32% | 114/131 |
| target_axis | 125 | 101 | 80.80% | 22.95% | 114/125 |
| target_rich | 104 | 90 | 86.54% | 20.45% | 98/104 |

Source-fixed uses the unchanged X194 dev threshold; all other releases use individual target calibration folds. Treat ambiguous answer repetitions and absent/malformed cases as unverified even if a proposed literal matches.

| Fold | train unique | calibration all | test all/unique | target-rich exact top1 | source-rich exact top1 | target-rich exact/releases |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 227 | 115 | 130/111 | 60 | 61 | 0/0 |
| 1 | 254 | 103 | 115/102 | 64 | 61 | 48/58 |
| 2 | 283 | 83 | 103/84 | 54 | 57 | 42/46 |
| 3 | 297 | 84 | 83/73 | 34 | 34 | 0/0 |
| 4 | 259 | 130 | 84/70 | 32 | 35 | 0/0 |

113 connected groups; every question tested once, dev once, fit in other folds only if eligible. Compared 8240 heldout arm/top-k and selective outcomes plus all calibration and test candidate logits, ten scaler reconstructions. Six deliberate corruptions rejected, both receipts and parameters byte-identical across runs. Manual independent audit 2.374s.

Five target fits for each model, shared preparation 1.229s, fitting 0.265s, scoring 0.884s, wall 2.933s (repeat 2.997s), peak RSS 183,680 KiB. Each serialized target model 1,199 (axis) or 1,871 (rich) bytes. This excludes X194 source training, paid API calls (none), physical power, and human review.

**Registered gates:** 3/6 passed. Target-rich gain vs source −4/440 (−0.91 pp), vs axis +1/440 (+0.23 pp), both fail. Evidence +224 bytes (+0.71%) passes; precision 90/104 (86.54%) fails; unique coverage 90/440 (20.45%) passes; audit passes. No tuning to rescue outcome.

## Reproduce

Use [pinned source manifest](source-manifest.json), [X194 replay](../X194-heldout-001/README.md) for source coefficients and receipts, and X195 [registered protocol](../../docs/hierarchical-group-adaptation-protocol.md). Python 3.12.16, NumPy 2.2.6, scikit-learn 1.6.1, threadpoolctl 3.8.0; local CPU, one thread for fitting. The source receipt/parameter digests must match the manifest.

```sh
python -m tools.x195_run /path/to/AITQA /path/to/X194/first /tmp/x195/first
python -m tools.x195_run /path/to/AITQA /path/to/X194/first /tmp/x195/repeat
python -m tools.x195_audit /path/to/AITQA /path/to/X194/first /tmp/x195/first /tmp/x195/repeat /tmp/x195/audit.json
```

Raw source, model coefficients and per-question receipts remain local. Aggregate [audit](audit.json), [timing](timing.json), [repeat](repeat-timing.json).
