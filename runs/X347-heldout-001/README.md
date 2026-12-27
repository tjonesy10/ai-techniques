# X347: Compact neural extractive specialist and transfer failure

[Frozen protocol](../../docs/compact-neural-span-transfer.md). 512 actual CPU ONNX forwards, no weight changes: same 192 calibration and 256 held SQuAD2 cases as X345 (128 answerable/128 impossible held); new 64 QuAC first questions, 32 per label, page-title disjoint; 484 possible and 39 impossible eligible source cases before balanced selection. Reader was SQuAD2-trained; no claim of model training independence, and QuAC model exposure is unknown. INT8 ONNX file 82,141,214 bytes, model load CPU 0.396s, load wall 0.370s; run wall 53.481s incl receipt preparation, peak process RSS 358,516 KiB incl loaded sources and runtime. Native gap >=0, calibrated gap >= -2.906280 selected on SQuAD calibration only.

| Dataset split | Policy | Correct exact released | Wrong released | Impossible released | Answerable held | Precision | Accepted mean F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| cal | always | 81 | 111 | 96 | 0 | 42.2% | 0.468 |
| cal | native | 79 | 18 | 3 | 2 | 81.4% | 0.905 |
| cal | calibrated | 80 | 18 | 3 | 1 | 81.6% | 0.906 |
| held | always | 103 | 153 | 128 | 0 | 40.2% | 0.447 |
| held | native | 91 | 48 | 29 | 18 | 65.5% | 0.716 |
| held | calibrated | 94 | 56 | 36 | 14 | 62.7% | 0.689 |
| transfer | always | 9 | 55 | 32 | 0 | 14.1% | 0.297 |
| transfer | native | 8 | 9 | 2 | 17 | 47.1% | 0.692 |
| transfer | calibrated | 8 | 14 | 5 | 15 | 36.4% | 0.591 |

Matched X345 always-answer lexical 8/128 and learned ranker 10/128; compact neural always-answer 103/128. Held answerable mean F1 0.895; QuAC 0.594. Strong proposal gains do not establish selective safety: SQuAD calibration precision 81.6% fell to 62.7% on held and 36.4% on QuAC. Native threshold held fewer incorrect releases but still failed precision. Recorded 3/7 frozen gates: matched_span_gain: pass; held_precision: fail; held_coverage: pass; held_impossible: fail; transfer_precision: fail; transfer_coverage: pass; transfer_impossible: fail. Do not adopt threshold as reliable verifier. More human-adjudicated valid paraphrases might increase exact-match scores; this test does not add them.

| Split | Native model inference CPU s | Tokenize+infer+span CPU s |
|---|---:|---:|
| cal | 6.803 | 15.564 |
| held | 10.622 | 24.185 |
| transfer | 11.273 | 38.928 |

These case-stage CPU totals exclude setup, receipt serialization, and audit; X345 held candidate+rank CPU ~1.48s, compact reader ~24.19s, but always-answer correct spans 103 vs 10. Different operations and quality levels, not equal-accuracy resource comparison. No dollar or power inference. Audit reconstructed 164,650 float32 native logits, 512 offsets and output labels, frozen calibration threshold; altered receipt rejected. No independent fresh model execution in the audit.

[Report](report.json) · [Lossless logit receipts](rows.jsonl) · [Audit](audit.json)
