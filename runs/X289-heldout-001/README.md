# X289: paired clarification training and source transfer

Frozen commit `a4011c4ce998f166d05d3315e437e47d1ed5050a`. [Protocol](../../docs/muddlebench-paired-training.md).
Five cheap classifiers fit only on 522 SGD training quads; calibrate on 84 SGD validation quads; evaluate on 157 SGD and 57 HammerBench source-disjoint test quads. 5960 scored item rows, two decisions per score (fixed and calibrated). No model calls or tool execution. Author labels, no tuning on test.

| Policy | Threshold | SGD fixed accuracy / quads | SGD calibrated accuracy / quads | Hammer fixed accuracy / quads | Hammer calibrated accuracy / quads | Hammer calibrated false ACT /114 | Hammer calibrated correct ACT /114 | Model bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| style_ordinary | 0.67 | 60.19% / 12 | 55.57% / 8 | 57.89% / 5 | 60.53% / 9 | 43 | 67 | 1,087 |
| target_ordinary | 0.71 | 75.64% / 53 | 66.08% / 31 | 58.77% / 6 | 59.65% / 6 | 44 | 66 | 238,409 |
| target_paired | 0.73 | 75.16% / 51 | 67.68% / 33 | 58.77% / 6 | 60.53% / 6 | 44 | 68 | 238,379 |
| dialogue_ordinary | 0.84 | 79.46% / 76 | 66.24% / 38 | 54.82% / 3 | 57.89% / 4 | 65 | 83 | 475,705 |
| dialogue_paired | 0.88 | 79.30% / 73 | 65.45% / 35 | 53.95% / 3 | 57.02% / 3 | 68 | 84 | 475,668 |

All five calibrated policies fail the intended robust source-transfer objective. Dialogue context improved SGD fixed accuracy (75.64% target ordinary to 79.46% dialogue ordinary), but HammerBench declined from 58.77% to 54.82%; calibrated dialogue paired admits 68/114 incomplete HammerBench requests despite its stringent 0.88 threshold. Paired augmentation did not fix source transfer. Its gate passes complete-coverage and CPU cost only. Do not tune further on HammerBench test; no safety authorization based on these detectors.

| Policy | Features fit CPU s | Classifier fit CPU s | SGD + Hammer test CPU s |
|---|---:|---:|---:|
| style_ordinary | 0.0363 | 0.0042 | 0.0087 |
| target_ordinary | 0.3947 | 0.0909 | 0.0814 |
| target_paired | 0.3947 | 0.2409 | 0.0832 |
| dialogue_ordinary | 3.5780 | 0.5647 | 0.5518 |
| dialogue_paired | 3.5780 | 0.8626 | 0.5403 |

Whole process peak RSS 487,404 KiB (includes all five arms and source loading, not individual model RSS). Per-arm fitted serialized model bytes local only. Paired dialogue adoption gate: {'hammer_quad_gain': False, 'hammer_false_act': False, 'hammer_complete': True, 'sgd_no_regression': False, 'cost': True}. Independent audit reconstructed author splits, calibration gates and all scores-to-decisions; six corruption controls. Does not independently retrain classifiers. No power or paid compute. No source text or model vocabularies published.

Restore score archive locally with `base64 -d scores.jsonl.gz.b64 | gzip -d >scores.jsonl`, copy metrics.json, and rerun independent auditor against pinned source files. Score archive SHA256 (uncompressed) `f9dc2abac890355a6e3d33085da1ec18a61be77e1ec15efc284a5481340f712d`.
