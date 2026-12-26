# X177: ordered binary operand diagnosis

**Both registered gates pass in the privileged, restricted test.** Given the exact two *unordered* source cell coordinates and subtraction/division operator, a 2,916-byte model trained on 418 table-disjoint HiTab examples correctly orders 84/104 (80.77%), +5.77 points over best simple baseline 78/104 (75%). Confidence >=.8 accepts 68/104, including 62 correct and six wrong (91.18% precision, 65.38% coverage). These six incorrect accepted orders change the numerical result. This is not sufficient for autonomous verified release.

[Protocol](../../docs/hitab-ordered-binding-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json) · [execution notes](execution-notes.md). Registered da32e4c502a9cc78a9a21698082cfc41039641bd, first freeze 402345efa4ac9aa703dde80129db1d03d23f4991, corrected freeze aff1c71d5f0e4a628ea347922284507f271718a7. Corrected test reused from X176 with a distinct role-order metric. Census: train 7,417, 418 eligible, 6,611 unsupported single formulas, 388 not single; test 1,584, 104 eligible, 1,404 unsupported single formulas, 76 not single. No missing references or invalid cell values among syntactically eligible ones. All 104 have numerically distinct reverse orders. Training 836 orientation rows, 58 features; no target training or calibration. The scorer does not see reference order or answer; the exact cell pair and operator are privileged annotation-derived inputs.

| Policy | Correct | Accepted | Precision | Subtraction correct /42 | Division correct /62 |
|---|---:|---:|---:|---:|---:|
| Canonical | 37 | 104 | 35.58% | 17 | 20 |
| Earliest exclusive mention | 57 | 104 | 54.81% | 24 | 33 |
| Descending numeric | 78 | 104 | 75.00% | 42 | 36 |
| Learned | 84 | 104 | 80.77% | 33 | 51 |
| Selective learned | 62 | 68 | 91.18% | 19/19 accepted | 43/49 accepted |

The aggregate gain hides a major division/subtraction contrast: descending numeric solves all 42 annotated differences, while learned wins on division and on NSF (17/22 vs 4/22), but regresses StatCan (67/82 vs74/82). Combining numeric subtraction with learned division would score 93/104 on this same sample, a **post hoc observation only**, not a new held-out result. Selective acceptance rejects 36 and accepts six wrong, all on division. Confidence is not a proof. A negative-valued difference in a different source could invalidate the numeric heuristic.

CPU fit and feature construction .648/.557 s, test scoring .170/.230 s, full process 1.229/1.182 s, peak RSS 205,652/205,392 KiB. Initial failed setup two seconds; no trained model or outcomes. Independent formula parser and coordinate evaluator check all 9,001 train/test questions, compare census, verify order-swap symmetry and scores, reject six corruptions; exact repeated model/ranking. No raw data/receipts distributed. Candidate ranker is not a semantic authority. Next remove oracle roles/coordinates and test the complete candidate/name/order/release path on externally authored tasks.

```sh
python -m tools.x177_run /path/to/hitab /tmp/x177-first
python -m tools.x177_run /path/to/hitab /tmp/x177-repeat
python -m tools.x177_audit /path/to/hitab /tmp/x177-first /tmp/x177-repeat /tmp/x177-audit.json
```
[Aggregate audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
