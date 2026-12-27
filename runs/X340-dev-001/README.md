# X340: Frozen-logit calibration on real natural-text evidence

[Frozen protocol](../../docs/frozen-logit-calibration-protocol.md). 48 distinct official BoolQ validation passages and questions, disjoint from X336/X338, 24 calibration and 24 held (12 yes/no each). Two fixed checkpoints, 96 actual next-token forwards, 384 choice max logits plus full-vocabulary normalization. Correctness target is fixed restricted choice; neither calibration nor thresholding changes an answer. A native invalid token and a restricted abstention are separate events.

| Backend | Confidence | Calibration Brier | Held Brier | Threshold from calibration | Held accepted | Held accepted correct | Held accepted wrong |
|---|---|---:|---:|---:|---:|---:|---:|
| dory1 | raw | 0.2701 | 0.1616 | none | 0/24 | 0 | 0 |
| dory1 | constant | 0.2483 | 0.2451 | none | 0/24 | 0 | 0 |
| dory1 | calibrated | 0.2182 | 0.1650 | none | 0/24 | 0 | 0 |
| inkling3 | raw | 0.2928 | 0.2535 | none | 0/24 | 0 | 0 |
| inkling3 | constant | 0.2431 | 0.2431 | none | 0/24 | 0 | 0 |
| inkling3 | calibrated | 0.1813 | 0.2010 | none | 0/24 | 0 | 0 |

Gates: dory1: 1/4 (brier_gain, coverage, accuracy); inkling3: 2/4 (coverage, accuracy). Lower Brier does not improve base correctness. A constant probability may fit better than an unreliable confidence feature. Even 24 zero-error independent observations cannot certify a 10% conditional error threshold with 95% one-sided confidence, and thresholds selected on the same observations need additional protection. The 8/24 coverage and 90% accuracy requirements here are development gates, **not** deployment certificates. Native and restricted readouts are paired from the same logits, not independent samples.

| Backend | Panel | Restricted correct | Native correct | Native invalid | Actual case CPU s | Input tokens |
|---|---|---:|---:|---:|---:|---:|
| dory1 | cal | 13/24 | 13/24 | 0 | 277.30 | 3606 |
| dory1 | held | 14/24 | 14/24 | 0 | 313.73 | 3544 |
| inkling3 | cal | 10/24 | 1/24 | 22 | 1450.89 | 3690 |
| inkling3 | held | 10/24 | 0/24 | 24 | 1258.30 | 3587 |

Full process including load, input preflight and each vocabulary scan:

- dory1_cal: 51.47 elapsed s; 280.56 CPU s; 3,270,100 KiB peak RSS.
- dory1_held: 56.15 elapsed s; 315.91 CPU s; 3,271,416 KiB peak RSS.
- inkling3_cal: 286.76 elapsed s; 1454.33 CPU s; 7,341,544 KiB peak RSS.
- inkling3_held: 274.30 elapsed s; 1262.23 CPU s; 7,401,896 KiB peak RSS.

Calibration CPU: dory1 0.005389s; inkling3 0.001963s (sklearn 1.6.1). Label-max mass uses max of token variants, not sum; log score is a proxy. Independent score audit reconstructs 96 readouts, 192 choices and 384 label logits from the unchanged archived source receipts; deliberate modified scored row rejected. Small selected development cohorts; pretraining exposure unknown; official labels, no external action or energy measurement.

[Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
