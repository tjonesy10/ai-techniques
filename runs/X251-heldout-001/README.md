# X251: more context did not improve balanced clarification routing

[Registered protocol](../../docs/financial-clarification-routing-protocol.md). Official PACIFIC validation: 1,982 author-labelled turns from 277 dialogues, 320 requiring clarification and 1,662 not. The exact-source grouped split of official train assigned 11,998 fit turns and 3,089 calibration turns, no matching validation source digests. Abg-CoQA transfer uses 3,620 fit and 911 calibration unique target turns; conflicting IDs removed as registered. The validation questions and labels were not part of fit/calibration. This tests detection only, not answer accuracy, clarification quality or release authority.

| Policy | Balanced accuracy | Correct routes | Wrong routes | Correct holds | Unnecessary holds | Route precision | Coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| Route all | 50.00% | 1662 | 320 | 0 | 0 | 83.85% | 100% |
| Year rule | 50.73% | 1328 | 251 | 69 | 334 | 84.10% | 79.67% |
| Abg transfer raw | 50.08% | 1509 | 290 | 30 | 153 | 83.88% | 90.77% |
| Abg transfer calibrated | 47.78% | 539 | 118 | 202 | 1123 | 82.04% | 33.15% |
| Question only | **82.36%** | 1408 | **64** | **256** | 254 | **95.65%** | 74.27% |
| Question + history | 81.60% | 1440 | 75 | 245 | 222 | 95.05% | 76.44% |
| Question + history + source | 82.03% | **1449** | 74 | 246 | **213** | 95.14% | 76.84% |

All three in-domain calibration policies selected threshold 0.50, so raw and calibrated results agree. Source-aware raw balanced accuracy is 0.33 points below question-only, not +3 points; source-calibrated ambiguity recall is 76.88%, below 80%. **2/4 gates pass (audit and repeat).** Question-only passes the registered numerical precision/coverage/recall conditions (95.65%, 74.27%, 80%) as a baseline, not an independently calibrated authorization mechanism. It still routes 64 author-ambiguous requests incorrectly. The source-aware variant instead reduces unnecessary holds by 41 at the expense of 10 more wrong routes. Raw ordinary accuracy (source 85.52%, question 83.96%, route-all 83.85%) conceals these tradeoffs. Transfer calibration precision 96.35% in source domain fell to 82.04% on PACIFIC; a confidence threshold is not portable evidence.

Independent raw-source lexical and numeric reconstruction, linear scores and calibrated thresholds: 7,928 validation score checks + 10,178 calibration score checks, 19,820 decisions, six corruptions rejected. Identical model and receipt bytes on repeat. No retraining by auditor; score and output audit only. Four model JSON artifacts 2,975,727 bytes combined; total candidate process CPU 2.349s; fit CPU .091/.181/.524/.647s and calibration+validation scoring CPU .023/.047/.139/.152s for transfer/question/history/source respectively. Peak RSS 253,608 KiB; excludes download, independent audit/repeat. No physical power or energy measurement.

Architecture: use task-specific inexpensive ambiguity detectors as provisional triage. Confirm unresolved exact scope explicitly; a confidence gate or larger context does not authorize commitment. Next isolate actual reply-to-scope binding on authored clarifications. This benchmark is finance-specific, prior answers are author-provided, source text is supplied, and label conventions can differ across domains. No general model or deployment claim.

Pinned source [PACIFIC](https://github.com/dengyang17/PACIFIC/tree/66a52ad4fd9eb7ad71e82a5c0bfb1de226366827/data/pacific), [paper](https://aclanthology.org/2022.emnlp-main.469/). No source records, per-question receipts or fitted weights republished.
