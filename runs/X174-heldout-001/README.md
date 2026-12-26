# X174: multi-row header context for exact cell candidates

**Primary gate passes on reused TAT-QA test with a new cell-location metric.** Explicitly adding the second header row in structurally eligible tables increases complete gold table-cell candidate sets at top five from 53.91% to 62.47%, at the same item budget and +8.50% selected bytes. A simple exploratory forward fill increases complete sets to 63.87% at +17.56% bytes versus flat. Neither implies verified semantic binding or answer generation.

[Protocol](../../docs/tatqa-cell-binding-candidates-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). Registered `1340a81fbcf83375c23c491fdf97b4db46b68fc3`; frozen `45390f678eb3e7058fb4d2c455f4e5955438fb54`. Same pinned TAT-QA test as X173; all 1,663 questions scored, 1,215 have mapped table cells (2,263 distinct question-cell references); 448 no table mappings. Zero invalid or empty mapped cell values. This includes table-side mapping for 482 table-text questions, not full evidence for those mixed tasks. No gold labels/answers/mappings input. Candidate labels are exact [row,col] coordinates. 126/277 contexts pass second-header structural heuristic (564/1215 eligible test questions). All candidates are nonempty cells including headers/row labels. Candidate serialization uses row label, corresponding first header, optional corresponding second header, cell text. BM25 independently scored, same candidate set. No model training.

| Policy | Complete mapped cell sets / 1215 | Micro recall | Selected cells | Selected bytes |
|---|---:|---:|---:|---:|
| Flat @1 | 34 | 6.01% | 1,215 | 62,808 |
| Flat @3 | 383 | 39.37% | 3,645 | 171,479 |
| Flat @5 | 655 | 60.63% | 6,075 | 281,050 |
| Flat @10 | 956 | 81.26% | 12,150 | 560,223 |
| Header @1 | 56 | 10.74% | 1,215 | 67,887 |
| Header @3 | 526 | 51.44% | 3,645 | 187,698 |
| Header @5 | 759 | 67.61% | 6,075 | 304,941 |
| Header @10 | 987 | 83.16% | 12,150 | 596,168 |
| Forward-fill @1 | 57 | 9.37% | 1,215 | 69,706 |
| Forward-fill @3 | 572 | 53.60% | 3,645 | 200,527 |
| Forward-fill @5 | 776 | 68.32% | 6,075 | 330,391 |
| Forward-fill @10 | 996 | 83.74% | 12,150 | 646,763 |

| Top five audit stratum | Flat | Header | Fill |
|---|---:|---:|---:|
| Explicit year, 864 | 546 (63.19%) | 648 (75.00%) | 662 (76.62%) |
| No explicit year, 351 | 109 (31.05%) | 111 (31.62%) | 114 (32.48%) |
| Inferred second header, 564 | 268 (47.52%) | 372 (65.96%) | 385 (68.26%) |
| No inferred second header, 651 | 387 (59.45%) | 387 (59.45%) | 391 (60.06%) |
| Table-only annotation, 733 | 374 (51.02%) | 443 (60.44%) | 458 (62.48%) |
| Table-text annotation, 482 | 281 (58.30%) | 316 (65.56%) | 318 (65.98%) |

The primary gain (+8.56 pp) comes almost entirely from explicit-year questions, as expected for the added date header. Non-year semantics remain difficult. Flat versus header uses identical candidate cell identities; forward fill assumes adjacent header grouping, not true merged-cell metadata. Gold coordinates are mapped locations, not proof of intended operand order or semantics. Complete candidate sets miss 456/1215 cases even in primary top-five arm. The correct next experiment is to distinguish field, year, operand role and comparison direction with independent constraints, preserve ambiguous options, and test a fresh table corpus or independent annotation split.

Local CPU all-question scoring times flat/header/fill 0.265/0.269/0.280 s; repeat 0.316/0.325/0.343 s; whole all-arm process peak RSS 157,976/157,844 KiB. Selected byte counts include header text duplication, not actual language-model tokens. No watts measured. Independently reconstruct all 1,663 × three rankings and score parity; 1,215 × 12 = 14,580 exact cell coverage policies audited, exact repeat and six corruption controls. No trained model, raw source or answer text published.

```sh
python -m tools.x174_run /path/to/tatqa
python -m tools.x174_run /path/to/tatqa --repeat
python -m tools.x174_audit /path/to/tatqa
```
[Audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
