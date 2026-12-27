# X345: Article-disjoint selective extractive text specialist

[Frozen protocol](../../docs/source-span-selective-proposal.md). 960 matched public SQuAD2 questions: 512 train, 192 separate calibration, 256 held (128 answerable, 128 impossible), article-disjoint with all X344 paragraphs excluded. Both arms share candidate source span enumeration, question features and exact normalization. Learned model logistic coefficients plus intercept occupy 192 bytes (not whole runtime or process size); 33,123 fitted positive/negative candidate rows with 355 positive and 23 features. Training CPU 3.1344s includes candidate construction/negative selection/fit. Held candidate counts 144,080, missing gold candidate in 5/128 answerable cases. Each method's operating point selected only on calibration. No trained neural model or external calls.

| Method | Always correct /128 | Top-5 exact recall /128 | Calibrated threshold | Held correct released | Wrong released | Impossible released | Answerable held | Precision | Held candidate+rank CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lexical | 8 | 32 | none | 0 | 0 | 0 | 128 | n/a | 1.3144 |
| learned | 10 | 20 | none | 0 | 0 | 0 | 128 | n/a | 1.4769 |

Frozen gates 2/6: gain: fail; recall: fail; precision: fail; coverage: fail; false_impossible: pass; cpu: pass. If no qualifying calibration threshold, HOLD all; precision undefined, not 100%. No empirical threshold certificate or guarantee under shift. CPU excludes data loading, receipt serialization and independent audit; model and lexical arms share candidate generation in measurement, charged separately in comparison.

Independent source audit regenerated candidate rankings from stored coefficient vector, verified offsets/digest and source labels for 896 calibration/held arm decisions, 4480 top-five entries, and both threshold fits; corrupted copied answer flag rejected. This is a narrow cheap text specialist on balanced source panels, not general problem solving. Exact spans are not sufficient to validate arbitrary claims; source annotations not independently adjudicated.

[Report](report.json) · [Source-offset receipts](rows.jsonl) · [Audit](audit.json)
