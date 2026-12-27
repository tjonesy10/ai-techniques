# X343: Independent selective-risk bounds across known/OOS mixtures

[Frozen protocol](../../docs/scoped-risk-bounds-protocol.md). 7,850 unique known and out-of-scope text rows, 4,500 classifier train, 550 calibrator fit, 1,400 cert, 1,400 separate held. Known-intent NB is frozen for score/certification. The 22 threshold-score pairs and 88 one-sided per-stratum confidence bounds are fixed before certification; Bonferroni alpha per bound 0.00056818. A bound under independent i.i.d. per-stratum deployment assumptions is **not** a guarantee about distribution shift within a stratum. Synthetic mixture rates from held strata, not repeated observed deployments. No threshold fitting on held.

| Score | Policy | Selected threshold | Held p=.1 coverage / risk | Held p=.5 coverage / risk | Feasible thresholds |
|---|---|---:|---:|---:|---:|
| raw | empirical | 0.2 | 49.6% / 5.4% | 29.6% / 11.8% | 4 |
| raw | known_only | 0.3 | 37.4% / 2.7% | 21.2% / 4.7% | 3 |
| raw | nominal | 0.3 | 37.4% / 2.7% | 21.2% / 4.7% | 3 |
| raw | robust | none | none | none | 0 |
| calibrated | empirical | 0.6 | 67.4% / 9.1% | 43.9% / 22.4% | 5 |
| calibrated | known_only | 0.8 | 50.5% / 4.9% | 30.3% / 11.9% | 4 |
| calibrated | nominal | 0.9 | 39.7% / 2.9% | 22.7% / 5.7% | 2 |
| calibrated | robust | none | none | none | 0 |

Preregistered gates: raw 2/6 (robust_nonempty, robust_held_risk, robust_coverage, robust_errors_vs_empirical); calibrated 2/6 (robust_nonempty, robust_held_risk, robust_coverage, robust_errors_vs_empirical). None means no feasible threshold, holding all; risk undefined for empty coverage. The robust certificate considers p∈[0,.5] under specified conditional distributions; no certificate beyond scope. Empirical baseline does not provide a finite-sample bound. All stratum counts and bound details for every threshold in report. CPU: train_cpu_s: 0.111370s; all_inference_cpu_s: 0.059586s; calibration_cpu_s: 0.007667s; threshold_search_cpu_s: 0.014888s. Inference includes source panel batch transforms and probabilities; training and calibration separate. No power, no real actions.

Audit independently fits classifier and calibrator, reproduces 3350 predictions, 22 threshold candidates and 88 bounds; intentionally altered copied scored row rejected. Fixed public dataset samples do not establish deployment independence; prior benchmark exposure unknown.

[Report](report.json) · [Audit](audit.json) · [Rows](rows.jsonl) · [Frozen manifest digest](manifest.sha256)
