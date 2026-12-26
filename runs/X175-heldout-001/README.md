# X175: weak-label learned cell candidate ranker

**Registered gate passes.** A 16-feature, 1,560-byte serialized logistic ranker trained on heuristic TagOp location labels improves complete gold mapped table-cell sets at five slots from 776/1,215 (63.87%) to 954/1,215 (78.52%), +14.65 points and 10.59% fewer selected representation bytes. Unlike simple header expansion, gains also extend to questions without explicit years. This is a reused TAT-QA test with newly trained component, not untouched generalization or semantic binding.

[Protocol](../../docs/tatqa-learned-cell-candidates-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Registration `81e6650da4ba4f64a1b121faee5c20aa23b0ac6a`; frozen implementation `41e032f2a7a227ab0f3fbee717d27abc9dfe8eb0`. Pinned TAT-QA author TagOp train: 2,201 contexts, 13,215 questions, 425,773 candidates, 18,080 heuristic positive cells on 9,707 questions, zero invalid mapped coordinates. Train/dev/test context IDs disjoint (2,201/278/277); no dev or test calibration. Author README describes generated mapping/facts as heuristic; training labels are not verified gold. All test questions scored without mapping, fact, answer, modality or derivation inputs. Gold test exact source coordinates used only for evaluation, table-side subset 1,215 of 1,663 questions, 2,263 mapped cells.

| Policy | Complete mapped cells /1215 | Micro cell recall | Selected cells | Selected representation bytes |
|---|---:|---:|---:|---:|
| Flat @5 | 655 | 60.63% | 6,075 | 281,050 |
| Header @5 | 759 | 67.61% | 6,075 | 304,941 |
| Fill @1 | 57 | 9.37% | 1,215 | 69,706 |
| Fill @3 | 572 | 53.60% | 3,645 | 200,527 |
| Fill @5 | 776 | 68.32% | 6,075 | 330,391 |
| Fill @10 | 996 | 83.74% | 12,150 | 646,763 |
| Learned @1 | 189 | 34.56% | 1,215 | 59,275 |
| Learned @3 | 793 | 69.73% | 3,645 | 181,749 |
| Learned @5 | 954 | 80.25% | 6,075 | 295,404 |
| Learned @10 | 1,073 | 88.95% | 12,150 | 584,268 |

Learned @3 slightly exceeds fill @5 complete sets (+17 net) with 40% fewer cells and 45% fewer representation bytes. Complete set agreement is not the same as each correct operand bound or full mixed-source evidence. Even top ten misses complete mapped sets on 142/1,215.

| Top-five audit stratum | Fill | Learned |
|---|---:|---:|
| Explicit year, 864 | 662 (76.62%) | 766 (88.66%) |
| No explicit year, 351 | 114 (32.48%) | 188 (53.56%) |
| Table, 733 | 458 (62.48%) | 581 (79.26%) |
| Table-text, 482 | 318 (65.98%) | 373 (77.39%) |

Fit including feature construction 13.392/13.622 s; all test feature construction and baseline scoring 1.771/1.952 s, additional learned scoring 0.460/0.566 s. Those baseline timings include building all features and three baselines, not standalone fill latency; X174 separate BM25 timing is a different run. Whole process peak RSS 362,168/361,156 KiB includes all training and test data. Model bytes exclude runtime/candidate source storage. No power measurement.

Independent auditor checks source/context disjointness, weak label census, all baseline BM25 scores, learned rank from stored scores, exact outputs against repeated model fit/scoring; 1,663 × 4 rankings and 1,215 ×16 = 19,440 coverage outcomes, six corrupted receipts rejected. No independently reimplemented fit. No raw text or model artifacts released. Next use independent corpus/annotation for transfer and evaluate exact ordered semantic role binding, not simply membership or coordinate recall.

```sh
python -m tools.x175_run /path/to/tatqa
python -m tools.x175_run /path/to/tatqa --repeat
python -m tools.x175_audit /path/to/tatqa
```
[Audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
