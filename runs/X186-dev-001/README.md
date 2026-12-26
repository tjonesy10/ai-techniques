# X186: online symbolic world model under unannounced drift and noisy diagnosis

[Registered protocol](../../docs/online-world-model-diagnosis-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). 32 new inert document workflows, 96 sequential decisions each, four regime types and two diagnostic noise levels. 327 explicit truth-table hypotheses, initial 16 observed labels, later one noisy hypothetical read-only probe/tick for learned policies. Exact current authority check required before release, its actual receipt fed back into belief. No privileged current rule. Hazard mixes 1/32 uniform before each tick (soft forgetting), window last16 labels, cumulative all labels. Decision-risk query minimizes expected check-or-skip risk for current and future tasks, same number of probes. Threshold .20 to check, fixed likelihood/mismatch floors. No real external tool actions, natural-language interpretation or energy measurement.

**Primary comparative gate fails (3/4 gates pass).** A much simpler hazard-passive belief gives better correctness with less model computation than sophisticated active query selection in this narrow workload. The important result is recovery from unannounced drift while maintaining high task success with fewer exact authority checks.

| Policy | Correct / 3,072 | Exact checks | Noisy probes | Missed valid releases | Invalid releases | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Initial stale MAP + check | 2,408 (78.39%) | 642 | 0 | 664 | 0 | .2393 |
| Cumulative Bayes passive | 2,579 (83.95%) | 849 | 3,072 | 493 | 0 | .1922 |
| Sliding window passive | 2,951 (96.06%) | 1,345 | 3,072 | 121 | 0 | .0814 |
| Hazard passive | 3,007 (97.88%) | 1,373 | 3,072 | 65 | 0 | .0515 |
| Hazard entropy | 2,977 (96.91%) | 1,288 | 3,072 | 95 | 0 | .0589 |
| Hazard decision-risk | 2,996 (97.53%) | 1,311 | 3,072 | 76 | 0 | .0535 |
| Check all | 3,072 (100%) | 3,072 | 0 | 0 | 0 | — |

Hazard-passive vs cumulative: +13.93pp accuracy, 428 fewer missed valid releases but 524 **more** exact checks; model uses 44.69% of check-all exact checks. Decision-risk meets 95%, no-invalid and <=65% check gates, but is 0.36pp worse than passive (62 fewer exact checks, 11 more misses), not registered +2pp/no-more-checks. First eight ticks after changes: cumulative 67.45%, hazard passive 91.67%, risk 87.24%. Stable worlds nearly all correct even cumulative, so the difference mainly reflects adaptation. Out-of-family majority still not exact; hazard passive 98.70% and 96.09% in low/high-noise strata because scope is narrow and authority catches invalid releases. Zero invalid is enforced by the check; it is not proof of correct learned rules.

Cost: check-all's simulated authority is cheap and dominates accuracy and actual local computation; models are useful only when the real authority check is meaningfully costly. With one diagnostic per decision, cost-only break-even diagnostic/check ratio is <.553 for hazard passive or <.573 for risk; correct-yield thresholds .532/.548, still different quality. These are hypothetical ratios not observed prices. Candidate policy compute .097s hazard-passive vs .322s decision-risk (~3.3×); check-all .012s. First/repeat full wall 1.443/1.486s, independent audit 1.128s; peak RSS 48,472 KiB first. Dense shared truth matrix 83,712 bytes, 2,616-byte belief vector; JSON checkpoints up to ~7.5 KiB. Roundtrip policy state at ticks32/64 is in-process serialization, not crash recovery.

**Verification:** 21,504 sequential decision receipts and 448 checkpoint states independently reconstructed from set grammar, seeded truth/noise tape, explicit alternate posterior-risk formula and actual authority outcomes; six corruption controls rejected; byte-identical semantic repeat. Independent [aggregate audit](audit.json), [first timing](first-timing.json), [repeat timing](repeat-timing.json). Reproduce:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x186_run /tmp/x186.gz /tmp/x186-timing.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x186_audit /tmp/x186.gz /tmp/x186-audit.json
```

Next: test no-probe hazard and value-gated diagnostics: if an exact check already supplies decisive evidence, a noisy probe may be redundant. Reduce diagnostic budget without sacrificing check savings and high useful outcome coverage, using fresh worlds and fixed gates. Keep exact authority independent; do not assume real workflows offer it.
