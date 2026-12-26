# X283: text-only missing-premise detection

Frozen commit `fcaaf6fa8e6770dd12113ef378823b821c519931`.
[Protocol](../../docs/missing-premise-detector.md); [primary paper](https://arxiv.org/abs/2608.16554v2);
[pinned dataset](https://huggingface.co/datasets/ant-intl/MPB_Missing-Premise-Benchmark/tree/5465d36698e82d980c3886685a944c5976e8348d).
Paired original and modified examples: 161 train, 52 validation, 61 heldout
(322/104/122 individual texts). No counterpart, edit label, rationale,
or source instruction supplied to the decision model. All results on a
single deterministic pair-disjoint evaluation split.

| Detector | Threshold | Both correct /61 | Missing held /61 | Originals allowed /61 | Balanced accuracy |
|--|--:|--:|--:|--:|--:|
| Always allow | — | 0 | 0 | 61 | 50.0% |
| Always hold | — | 0 | 61 | 0 | 50.0% |
| Independent random (expected) | — | 15.25 | 30.5 | 30.5 | 50.0% |
| Style fixed | 0.50 | 23 | 38 | 44 | 67.21% |
| Style calibrated | 0.40 | 21 | 52 | 28 | 65.57% |
| Lexical fixed/calibrated | 0.50 | 43 | 53 | 49 | 83.61% |

Lexical improves paired correctness by 22/61 (36.07 percentage points) vs
calibrated style, with 8 rather than 9 unsupported answer classifications.
It allows 49/61 originals (80.33%) but withholds only 53/61 modified texts
(86.89%), missing the preregistered 90% threshold. Three of four gates
pass; no adoption. Accuracy for missing numerical premises is 10/12
and for unquantifiable relationships 22/27; category counts vary greatly.
The model could learn source rewriting artifacts rather than the logic
of missing premises. Original labels are author-reported human-verified
pair annotations, not an independent semantic adjudication; no actual
answers generated or evaluated. No RL and no neural model calls. These
are classification diagnostics, not ACA-RL's five-way Behavior Score.

| Detector | Pickled bytes | Fit CPU s | Heldout scoring CPU s (122 texts) |
|--|--:|--:|--:|
| Style | 1,345 | 0.017869 | 0.004468 |
| Lexical | 603,745 | 0.154664 | 0.026875 |

scikit-learn version and all per-category metrics in receipt, single
BLAS/OMP thread; process wall 1.675 s, user 1.232 s, system 0.440 s
(including imports). RSS not measured; no power or paid compute.
Independent audit: all 274 source pairs, 904 individual decision receipts,
calibration/gates and six corruptions verified. Predictions themselves not
independently retrained. Compressed receipt has source hashes only:
`base64 -d report.json.gz.b64 | gzip -dc > /tmp/x283/report.json`.
Next: actual Dory and Inkling on a preregistered heldout subset of these
pairs, compare standalone classification with an explicit sufficiency
instruction and the frozen cheap detector. Then test external transfer.
