# X194: source-only learned header scoring has weak transfer

[Protocol](../../docs/hierarchical-source-transfer-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Pinned HiTab government/statistical source and reused AIT-QA 515 target questions. No target model or threshold fitting. Source train 7,417, removed 86 exact body hash overlaps across dev/target, 3,353 ineligible, retained 3,978 unique annotated single-cell lookup questions (486,730 candidate cells); 944 eligible source dev. Rich 25 feature and axis-only 4 feature scikit-learn logistic rankers. Target 440 unique inferred answer coordinates, 75 other including malformed. X193 fixed axis and full headline counts match exactly.

**3/5 gates pass; transfer superiority and precision fail.** Target rich LR 248/440 = 56.36% vs axis243/440 =55.23%, +1.14pp below +5pp. Top1 evidence31,492 B vs32,650 (−3.55%); model 1,871 B. Answer match283/515 vs274 (+1.75pp). Source dev rich top3 736/944 vs690; target top3 333/440 vs328. Axis-only LR slightly regresses at target top1. Rich top5 target is worse than axis despite source dev advantage.

| Split / arm | Exact coordinate @1 | @3 | @5 | Answer @1 | Top1 evidence bytes |
|---|---:|---:|---:|---:|---:|
| dev axis | 420/944 | 690 | 746 | 424/944 | 65,345 |
| dev full | 390/944 | 692 | 762 | 393/944 | 63,010 |
| dev axis_lr | 433/944 | 718 | 777 | 437/944 | 63,257 |
| dev rich_lr | 432/944 | 736 | 799 | 441/944 | 62,354 |
| target axis | 243/440 | 328 | 356 | 274/515 | 32,650 |
| target full | 237/440 | 314 | 349 | 268/515 | 31,991 |
| target axis_lr | 241/440 | 318 | 355 | 273/515 | 32,127 |
| target rich_lr | 248/440 | 333 | 353 | 283/515 | 31,492 |

**Calibration does not transfer.** Source dev axis-LR gate .90 probability/.10 margin 90/99 (90.91% exact), target163/204 (79.90% exact; 180/204 exact answer strings). Source dev rich .60/.20 47/52 (90.38% exact), target115/145 (79.31% exact; 122/145 answer strings). Rich exact coverage115/440 (26.14%) meets >=20% but precision fails. Source calibration was already conditional on eligible known-source queries; it never proves unsupported/ambiguous rejection. No rule can declare unchecked releases reliable from these scores.

Fit including feature preparation and source loading18.585s; total25.925s and 643,968 KiB peak. Axis-LR 1,199 B vs rich1,871 B serialized; score both dev/target features4.669s, axis LR .556s, rich .401s. Repeat25.963s,646,188 KiB. Independent audit10.669s,267,624 KiB. Times include all eligible train/dev/target workload; no measured human cost or watts. Source-only performance remains workload dependent.

**Audit:** 17,508 arm/k outcomes across 944 source dev and 515 target, 486,730 source train cells enumerated, source labels/reindexed paths independently reconstructed, all candidate features and logit probabilities recalculated from local coefficients, exact rank/bytes/matches and calibration verified, six corruptions rejected. Byte-identical model parameter JSON and receipts from both fits. [Audit](audit.json) · [Timing](timing.json) · [Repeat](repeat-timing.json). Raw source, receipts and coefficients remain local.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.x194_run /path/to/HiTab /path/to/AITQA /tmp/x194-first
python -m tools.x194_run /path/to/HiTab /path/to/AITQA /tmp/x194-repeat
python -m tools.x194_audit /path/to/HiTab /path/to/AITQA /tmp/x194-first /tmp/x194-repeat /tmp/x194-audit.json
```

Next: test table-group-disjoint target adaptation and calibrate on separate held-out table groups. No confidence threshold tuning on X194 target results.
