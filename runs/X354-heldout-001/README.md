# X354: Actual frozen small-model forecasts against exact probabilities

[Frozen protocol](../../docs/frozen-model-probability-forecast-protocol.md) · [Prompt manifest](manifest.json) · [Report](report.json) · [Audit](audit.json)

12 unfiltered source-generated synthetic peer-review cases, two visibility regimes and two opposite A/B label orders, 48 actual forwards per model. Actual probabilities are restricted softmax of maximum label-token logits, not full-vocabulary probabilities or elicited numerical forecasts. Sample outcomes are distinct from exact posterior probabilities; policy regret uses declared artificial costs and is post-inference replay, not actual model actions. No learned calibration.

| Backend | Regime | Predictor | Memos | Posterior MSE | KL | Sample accuracy | Mean regret |
|---|---|---|---:|---:|---:|---:|---:|
| dory1 | low | uniform | 12 | 0.23880 | 0.65152 | 0.917 | 0.34400 |
| dory1 | low | population | 12 | 0.09665 | 0.34432 | 0.917 | 0.13889 |
| dory1 | low | type_prior | 12 | 0.09926 | 0.35139 | 0.917 | 0.23378 |
| dory1 | low | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| dory1 | low | order0 | 12 | 0.51569 | 1.29100 | 0.083 | 1.01367 |
| dory1 | low | order1 | 12 | 0.18069 | 0.53318 | 0.833 | 0.37172 |
| dory1 | low | average | 12 | 0.31777 | 0.81127 | 0.083 | 0.61322 |
| dory1 | high | uniform | 12 | 0.20590 | 0.54462 | 0.917 | 0.29639 |
| dory1 | high | population | 12 | 0.09141 | 0.29870 | 0.917 | 0.16245 |
| dory1 | high | type_prior | 12 | 0.09268 | 0.30216 | 0.917 | 0.19203 |
| dory1 | high | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| dory1 | high | order0 | 12 | 0.49617 | 1.24467 | 0.083 | 1.11312 |
| dory1 | high | order1 | 12 | 0.12219 | 0.37186 | 0.917 | 0.32243 |
| dory1 | high | average | 12 | 0.25721 | 0.64812 | 0.083 | 0.53003 |
| dory1 | pooled | uniform | 24 | 0.22235 | 0.59807 | 0.917 | 0.32020 |
| dory1 | pooled | population | 24 | 0.09403 | 0.32151 | 0.917 | 0.15067 |
| dory1 | pooled | type_prior | 24 | 0.09597 | 0.32677 | 0.917 | 0.21290 |
| dory1 | pooled | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| dory1 | pooled | order0 | 24 | 0.50593 | 1.26783 | 0.083 | 1.06339 |
| dory1 | pooled | order1 | 24 | 0.15144 | 0.45252 | 0.875 | 0.34708 |
| dory1 | pooled | average | 24 | 0.28749 | 0.72969 | 0.083 | 0.57163 |
| inkling3 | low | uniform | 12 | 0.23880 | 0.65152 | 0.917 | 0.34400 |
| inkling3 | low | population | 12 | 0.09665 | 0.34432 | 0.917 | 0.13889 |
| inkling3 | low | type_prior | 12 | 0.09926 | 0.35139 | 0.917 | 0.23378 |
| inkling3 | low | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| inkling3 | low | order0 | 12 | 0.75997 | 2.29290 | 0.083 | 1.48500 |
| inkling3 | low | order1 | 12 | 0.07782 | 0.28489 | 0.917 | 0.13889 |
| inkling3 | low | average | 12 | 0.25317 | 0.68027 | 0.083 | 0.61322 |
| inkling3 | high | uniform | 12 | 0.20590 | 0.54462 | 0.917 | 0.29639 |
| inkling3 | high | population | 12 | 0.09141 | 0.29870 | 0.917 | 0.16245 |
| inkling3 | high | type_prior | 12 | 0.09268 | 0.30216 | 0.917 | 0.19203 |
| inkling3 | high | oracle | 12 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| inkling3 | high | order0 | 12 | 0.65998 | 1.92159 | 0.083 | 1.33064 |
| inkling3 | high | order1 | 12 | 0.08341 | 0.27375 | 0.917 | 0.16245 |
| inkling3 | high | average | 12 | 0.21496 | 0.56274 | 0.167 | 0.50378 |
| inkling3 | pooled | uniform | 24 | 0.22235 | 0.59807 | 0.917 | 0.32020 |
| inkling3 | pooled | population | 24 | 0.09403 | 0.32151 | 0.917 | 0.15067 |
| inkling3 | pooled | type_prior | 24 | 0.09597 | 0.32677 | 0.917 | 0.21290 |
| inkling3 | pooled | oracle | 24 | 0.00000 | 0.00000 | 1.000 | 0.00000 |
| inkling3 | pooled | order0 | 24 | 0.70998 | 2.10724 | 0.083 | 1.40782 |
| inkling3 | pooled | order1 | 24 | 0.08062 | 0.27932 | 0.917 | 0.15067 |
| inkling3 | pooled | average | 24 | 0.23406 | 0.62151 | 0.125 | 0.55850 |

Gates:
- dory1: 0/5 gates; order gap 0.3864; both_regime_mse=False, order_gap=False, pooled_mse=False, regret=False, sampled_accuracy=False
- inkling3: 0/5 gates; order gap 0.8026; both_regime_mse=False, order_gap=False, pooled_mse=False, regret=False, sampled_accuracy=False

Measured process and inference costs:
- dory1: process CPU 778.56s, wall 136.25s, peak RSS 3,271,332 KiB; actual pooled forward CPU 775.11s.
- inkling3: process CPU 3587.70s, wall 706.31s, peak RSS 7,228,616 KiB; actual pooled forward CPU 3582.26s.

Independent source scalar posterior check, fixed prompt hashes, raw logits, preflight tokens and numerical scoring reconstructed all 96 rows and rejected a perturbed receipt. 12 synthetic cases, no actual peer-review decisions or real-world calibration claim; source model training exposure unknown; no new power measurements.
