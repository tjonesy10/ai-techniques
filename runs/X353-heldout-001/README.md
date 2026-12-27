# X353: Value of evidence under exact synthetic uncertainty

[Frozen protocol](../../docs/exact-posterior-query-value-protocol.md) · [Source manifest](source-manifest.json) · [Report](report.json)

All 19,683 full substantive assignments and 34,992 projected patterns across four observation regimes agreed with the independent scalar implementation (maximum posterior discrepancy 4.45e-16). The three paper regimes reproduced Bayes error .033696, .090785 and .108585. The exact synthetic posterior and explicit action losses are assumed, not inferred by an LLM.

Expected population total loss (decision loss plus query cost); lower is better. A/R denotes false-accept/false-reject cost.

| A/R | Query cost | None | Novelty | Validity | Both | Uncertainty band | Adaptive | Adaptive queries/case |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [1, 1] | 0.01 | 0.10859 | 0.09347 | 0.10079 | 0.05370 | 0.08119 | 0.03988 | 0.589 |
| [1, 1] | 0.025 | 0.10859 | 0.10847 | 0.11579 | 0.08370 | 0.08350 | 0.04811 | 0.542 |
| [1, 1] | 0.05 | 0.10859 | 0.13347 | 0.14079 | 0.13370 | 0.08734 | 0.06162 | 0.526 |
| [3, 1] | 0.01 | 0.15670 | 0.14008 | 0.12050 | 0.08211 | 0.11845 | 0.06832 | 0.622 |
| [3, 1] | 0.025 | 0.15670 | 0.15508 | 0.13550 | 0.11211 | 0.12012 | 0.07765 | 0.622 |
| [3, 1] | 0.05 | 0.15670 | 0.18008 | 0.16050 | 0.16211 | 0.12289 | 0.09058 | 0.439 |
| [1, 3] | 0.01 | 0.19863 | 0.13228 | 0.16972 | 0.09268 | 0.12889 | 0.07886 | 0.589 |
| [1, 3] | 0.025 | 0.19863 | 0.14728 | 0.18472 | 0.12268 | 0.13322 | 0.08709 | 0.542 |
| [1, 3] | 0.05 | 0.19863 | 0.17228 | 0.20972 | 0.17268 | 0.14043 | 0.10062 | 0.526 |

Adaptive query choice minimized total expected loss across all nine settings, with independent full-state path audit and corruption rejection. At symmetric loss and query cost .01, total loss falls from .10859 to .03988 (63.3%); adaptive policy spends only .589 queries/case instead of two (70.6% fewer queries). Complete enumeration and audits used 3.95 CPU seconds. All four preregistered gates passed. These results are exact relative to the finite generator, not evidence of real peer-review probabilities, true monetary value, model forecast quality or general-purpose planning. No additional model inference, paid computation, or power measurement.

Next: measure model forecast error and regret under the same utilities, with order-swapped option prompts and distinct missing-information regimes.
