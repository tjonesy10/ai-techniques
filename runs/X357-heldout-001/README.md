# X357: Frozen compact text decision encoders

[Frozen protocol](../../docs/compact-decision-encoder-protocol.md) · [Model pins](model-manifest.json) · [Prompt manifest](prompt-manifest.json) · [Report](report.json) · [Audit](audit.json)

244 actual CPU ONNX forwards: 120 memos and two independently encoded options per backend. Memos are synthetic peer-review cases (12 common with X354, 24 fresh held, 24 independent calibration, each with two visibility regimes); sampled outcomes and independently verified exact posteriors are different targets. Calibrated scores use only the separate synthetic exact-posterior fit cohort. Distinct exports and quantization paths prevent causal claims about fine-tuning alone. Restriction to two label options is not an operational authorization mechanism.

| Backend | Cohort | Regime | Predictor | Memos | Posterior MSE | KL | Sample accuracy | Mean regret |
|---|---|---|---|---:|---:|---:|---:|---:|
| e5-small | matched | low | calibrated | 12 | 0.08538 | 0.31306 | 0.917 | 0.08333 |
| e5-small | matched | low | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | matched | low | population | 12 | 0.09665 | 0.34432 | 0.917 | 0.13889 |
| e5-small | matched | low | raw | 12 | 0.41363 | 1.01955 | 0.083 | 0.61322 |
| e5-small | matched | low | type_prior | 12 | 0.09926 | 0.35139 | 0.917 | 0.23378 |
| e5-small | matched | low | uniform | 12 | 0.23880 | 0.65152 | 0.917 | 0.34400 |
| e5-small | matched | high | calibrated | 12 | 0.08190 | 0.27201 | 0.917 | 0.10532 |
| e5-small | matched | high | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | matched | high | population | 12 | 0.09141 | 0.29870 | 0.917 | 0.16245 |
| e5-small | matched | high | raw | 12 | 0.35636 | 0.86124 | 0.083 | 0.53003 |
| e5-small | matched | high | type_prior | 12 | 0.09268 | 0.30216 | 0.917 | 0.19203 |
| e5-small | matched | high | uniform | 12 | 0.20590 | 0.54462 | 0.917 | 0.29639 |
| e5-small | matched | pooled | calibrated | 24 | 0.08364 | 0.29253 | 0.917 | 0.09433 |
| e5-small | matched | pooled | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | matched | pooled | population | 24 | 0.09403 | 0.32151 | 0.917 | 0.15067 |
| e5-small | matched | pooled | raw | 24 | 0.38500 | 0.94040 | 0.083 | 0.57163 |
| e5-small | matched | pooled | type_prior | 24 | 0.09597 | 0.32677 | 0.917 | 0.21290 |
| e5-small | matched | pooled | uniform | 24 | 0.22235 | 0.59807 | 0.917 | 0.32020 |
| e5-small | fresh | low | calibrated | 24 | 0.14532 | 0.44090 | 0.792 | 0.23292 |
| e5-small | fresh | low | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | fresh | low | population | 24 | 0.15535 | 0.46906 | 0.792 | 0.32708 |
| e5-small | fresh | low | raw | 24 | 0.36946 | 0.92061 | 0.208 | 0.58150 |
| e5-small | fresh | low | type_prior | 24 | 0.15468 | 0.46723 | 0.792 | 0.31808 |
| e5-small | fresh | low | uniform | 24 | 0.24051 | 0.65002 | 0.792 | 0.38558 |
| e5-small | fresh | high | calibrated | 24 | 0.10672 | 0.32141 | 0.792 | 0.15585 |
| e5-small | fresh | high | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | fresh | high | population | 24 | 0.11807 | 0.35388 | 0.792 | 0.24635 |
| e5-small | fresh | high | raw | 24 | 0.32705 | 0.79354 | 0.208 | 0.51573 |
| e5-small | fresh | high | type_prior | 24 | 0.11777 | 0.35300 | 0.792 | 0.25582 |
| e5-small | fresh | high | uniform | 24 | 0.20711 | 0.54343 | 0.792 | 0.31483 |
| e5-small | fresh | pooled | calibrated | 48 | 0.12602 | 0.38115 | 0.792 | 0.19438 |
| e5-small | fresh | pooled | oracle | 48 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| e5-small | fresh | pooled | population | 48 | 0.13671 | 0.41147 | 0.792 | 0.28672 |
| e5-small | fresh | pooled | raw | 48 | 0.34825 | 0.85708 | 0.208 | 0.54862 |
| e5-small | fresh | pooled | type_prior | 48 | 0.13622 | 0.41011 | 0.792 | 0.28695 |
| e5-small | fresh | pooled | uniform | 48 | 0.22381 | 0.59672 | 0.792 | 0.35021 |
| e5-small | calibration | low | calibrated | 24 | 0.13822 | 0.38940 | 0.708 | 0.25408 |
| e5-small | calibration | low | oracle | 24 | 0.00000 | 0.00000 | 0.958 | 0.00000 |
| e5-small | calibration | low | population | 24 | 0.14939 | 0.41920 | 0.708 | 0.35125 |
| e5-small | calibration | low | raw | 24 | 0.32011 | 0.77639 | 0.292 | 0.48294 |
| e5-small | calibration | low | type_prior | 24 | 0.14828 | 0.41617 | 0.708 | 0.32031 |
| e5-small | calibration | low | uniform | 24 | 0.20634 | 0.53768 | 0.708 | 0.33719 |
| e5-small | calibration | high | calibrated | 24 | 0.08465 | 0.24018 | 0.708 | 0.17625 |
| e5-small | calibration | high | oracle | 24 | 0.00000 | 0.00000 | 0.875 | 0.00000 |
| e5-small | calibration | high | population | 24 | 0.08823 | 0.24972 | 0.708 | 0.23064 |
| e5-small | calibration | high | raw | 24 | 0.26042 | 0.61120 | 0.292 | 0.37251 |
| e5-small | calibration | high | type_prior | 24 | 0.08700 | 0.24639 | 0.708 | 0.19525 |
| e5-small | calibration | high | uniform | 24 | 0.14421 | 0.36607 | 0.708 | 0.21411 |
| e5-small | calibration | pooled | calibrated | 48 | 0.11144 | 0.31479 | 0.708 | 0.21517 |
| e5-small | calibration | pooled | oracle | 48 | 0.00000 | 0.00000 | 0.917 | 0.00000 |
| e5-small | calibration | pooled | population | 48 | 0.11881 | 0.33446 | 0.708 | 0.29095 |
| e5-small | calibration | pooled | raw | 48 | 0.29027 | 0.69380 | 0.292 | 0.42773 |
| e5-small | calibration | pooled | type_prior | 48 | 0.11764 | 0.33128 | 0.708 | 0.25778 |
| e5-small | calibration | pooled | uniform | 48 | 0.17528 | 0.45187 | 0.708 | 0.27565 |
| verdict-small | matched | low | calibrated | 12 | 0.09823 | 0.34893 | 0.917 | 0.24911 |
| verdict-small | matched | low | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | matched | low | population | 12 | 0.09665 | 0.34432 | 0.917 | 0.13889 |
| verdict-small | matched | low | raw | 12 | 0.85096 | 3.38023 | 0.083 | 1.48500 |
| verdict-small | matched | low | type_prior | 12 | 0.09926 | 0.35139 | 0.917 | 0.23378 |
| verdict-small | matched | low | uniform | 12 | 0.23880 | 0.65152 | 0.917 | 0.34400 |
| verdict-small | matched | high | calibrated | 12 | 0.08991 | 0.29520 | 0.917 | 0.24334 |
| verdict-small | matched | high | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | matched | high | population | 12 | 0.09141 | 0.29870 | 0.917 | 0.16245 |
| verdict-small | matched | high | raw | 12 | 0.76201 | 3.00326 | 0.083 | 1.33064 |
| verdict-small | matched | high | type_prior | 12 | 0.09268 | 0.30216 | 0.917 | 0.19203 |
| verdict-small | matched | high | uniform | 12 | 0.20590 | 0.54462 | 0.917 | 0.29639 |
| verdict-small | matched | pooled | calibrated | 24 | 0.09407 | 0.32207 | 0.917 | 0.24623 |
| verdict-small | matched | pooled | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | matched | pooled | population | 24 | 0.09403 | 0.32151 | 0.917 | 0.15067 |
| verdict-small | matched | pooled | raw | 24 | 0.80648 | 3.19175 | 0.083 | 1.40782 |
| verdict-small | matched | pooled | type_prior | 24 | 0.09597 | 0.32677 | 0.917 | 0.21290 |
| verdict-small | matched | pooled | uniform | 24 | 0.22235 | 0.59807 | 0.917 | 0.32020 |
| verdict-small | fresh | low | calibrated | 24 | 0.14868 | 0.45175 | 0.792 | 0.25064 |
| verdict-small | fresh | low | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | fresh | low | population | 24 | 0.15535 | 0.46906 | 0.792 | 0.32708 |
| verdict-small | fresh | low | raw | 24 | 0.74073 | 2.84351 | 0.208 | 1.30667 |
| verdict-small | fresh | low | type_prior | 24 | 0.15468 | 0.46723 | 0.792 | 0.31808 |
| verdict-small | fresh | low | uniform | 24 | 0.24051 | 0.65002 | 0.792 | 0.38558 |
| verdict-small | fresh | high | calibrated | 24 | 0.11147 | 0.33665 | 0.792 | 0.23689 |
| verdict-small | fresh | high | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | fresh | high | population | 24 | 0.11807 | 0.35388 | 0.792 | 0.24635 |
| verdict-small | fresh | high | raw | 24 | 0.71047 | 2.71577 | 0.208 | 1.25088 |
| verdict-small | fresh | high | type_prior | 24 | 0.11777 | 0.35300 | 0.792 | 0.25582 |
| verdict-small | fresh | high | uniform | 24 | 0.20711 | 0.54343 | 0.792 | 0.31483 |
| verdict-small | fresh | pooled | calibrated | 48 | 0.13008 | 0.39420 | 0.792 | 0.24376 |
| verdict-small | fresh | pooled | oracle | 48 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| verdict-small | fresh | pooled | population | 48 | 0.13671 | 0.41147 | 0.792 | 0.28672 |
| verdict-small | fresh | pooled | raw | 48 | 0.72560 | 2.77964 | 0.208 | 1.27877 |
| verdict-small | fresh | pooled | type_prior | 48 | 0.13622 | 0.41011 | 0.792 | 0.28695 |
| verdict-small | fresh | pooled | uniform | 48 | 0.22381 | 0.59672 | 0.792 | 0.35021 |
| verdict-small | calibration | low | calibrated | 24 | 0.14489 | 0.40774 | 0.708 | 0.35636 |
| verdict-small | calibration | low | oracle | 24 | 0.00000 | 0.00000 | 0.958 | 0.00000 |
| verdict-small | calibration | low | population | 24 | 0.14939 | 0.41920 | 0.708 | 0.35125 |
| verdict-small | calibration | low | raw | 24 | 0.66523 | 2.72998 | 0.292 | 1.14944 |
| verdict-small | calibration | low | type_prior | 24 | 0.14828 | 0.41617 | 0.708 | 0.32031 |
| verdict-small | calibration | low | uniform | 24 | 0.20634 | 0.53768 | 0.708 | 0.33719 |
| verdict-small | calibration | high | calibrated | 24 | 0.08618 | 0.24436 | 0.708 | 0.20797 |
| verdict-small | calibration | high | oracle | 24 | 0.00000 | 0.00000 | 0.875 | 0.00000 |
| verdict-small | calibration | high | population | 24 | 0.08823 | 0.24972 | 0.708 | 0.23064 |
| verdict-small | calibration | high | raw | 24 | 0.59839 | 2.50066 | 0.292 | 1.02264 |
| verdict-small | calibration | high | type_prior | 24 | 0.08700 | 0.24639 | 0.708 | 0.19525 |
| verdict-small | calibration | high | uniform | 24 | 0.14421 | 0.36607 | 0.708 | 0.21411 |
| verdict-small | calibration | pooled | calibrated | 48 | 0.11553 | 0.32605 | 0.708 | 0.28217 |
| verdict-small | calibration | pooled | oracle | 48 | 0.00000 | 0.00000 | 0.917 | 0.00000 |
| verdict-small | calibration | pooled | population | 48 | 0.11881 | 0.33446 | 0.708 | 0.29095 |
| verdict-small | calibration | pooled | raw | 48 | 0.63181 | 2.61532 | 0.292 | 1.08604 |
| verdict-small | calibration | pooled | type_prior | 48 | 0.11764 | 0.33128 | 0.708 | 0.25778 |
| verdict-small | calibration | pooled | uniform | 48 | 0.17528 | 0.45187 | 0.708 | 0.27565 |

Gates: calibrated_vs_prior=True; calibrated_vs_raw=True; raw_vs_base=False; regret_vs_prior=True; audit_and_corruption=True.

Measured CPU/runtime:
- e5-small: model file 118,346,824 bytes; 122 forward CPU 3.862s, wall 3.868s; setup CPU 2.890s; peak RSS 608,632 KiB; calibration T=1.0, bias=-2.0.
- verdict-small: model file 118,070,929 bytes; 122 forward CPU 2.364s, wall 2.374s; setup CPU 2.628s; peak RSS 582,124 KiB; calibration T=4.0, bias=-2.0.

Audit reconstructed all stored embeddings' scalar cosine scores, source posteriors, prompt hashes, fit-only calibration selection, and report; altered score rejected. This is synthetic probability forecasting, not real-world forecasts, actual decisions, or energy measurement.

## Matched comparison (24 memos)

| Model | Predictor | Posterior MSE | Mean regret | Forward CPU / memo (s) |
|---|---|---:|---:|---:|
| e5-small | raw | 0.38500 | 0.57163 | 0.01724 |
| e5-small | calibrated | 0.08364 | 0.09433 | 0.01724 |
| verdict-small | raw | 0.80648 | 1.40782 | 0.01767 |
| verdict-small | calibrated | 0.09407 | 0.24623 | 0.01767 |
| dory1 | both label orders averaged | 0.28749 | 0.57163 | 32.29609 |
| inkling3 | both label orders averaged | 0.23406 | 0.55850 | 149.26091 |

Encoders used one CPU thread and cached fixed option embeddings; general models used six CPU threads and two label-order forwards per memo. Calibrated encoders also had 48 exact-posterior calibration memos. These are distinct interfaces and resources, not a controlled architecture or training ablation. CPU per memo excludes startup, scoring, and calibration.
