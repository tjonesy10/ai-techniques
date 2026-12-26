# X139: Bayesian correctness head over a frozen compact neural router

## Outcome

All preregistered gates failed. The learned point and Bayesian heads did better than raw score at separating useful tool-name candidates (raw threshold could not meet calibration targets). But the posterior does not yield reliable autonomous routing. On 256 fresh BFCL requests (128 relevant/128 irrelevant), fitted on 256 prior examples and calibrated on 512 different prior examples:

| Head | Selected | Correct | Wrong | Precision | Irrelevance rejection |
|---|---:|---:|---:|---:|---:|
| Raw score | 0 | 0 | 0 | undefined | 100% (vacuous) |
| Regularized MAP | 67 | 59 | 8 | 88.06% | 94.53% |
| Laplace posterior predictive | 67 | 59 | 8 | 88.06% | 94.53% |
| Posterior 5th percentile | 61 | 54 | 7 | 88.52% | 95.31% |

Predictive mean NLL 0.442342 vs MAP 0.451293, 1.983% improvement, just short of the preregistered 2% target. Brier 0.132588 vs 0.132748. At matched 64 selections, lower bound has 57 correct vs MAP/mean 56 and raw 51; at 128 all learned heads 97 vs raw 92. On 39 fresh cases where no tool names occurred in training MAP and mean were correct on 4 of 6 selected; lower 3 of 5. No method meets 90% held-out precision; both Bayesian acceptance improvements fail.

This is Bayesian last-layer approximate inference, **not** a Bayesian full neural network. The lower percentile is epistemic model score uncertainty under the chosen prior/likelihood, not a frequentist calibrated coverage promise. It cannot serve as authority.

## Reproduction and cost

Use X136 verified score and receipt, X137 receipt (and frozen X138 source-selection implementation). See [protocol](../../docs/bayesian-tool-uncertainty-protocol.md), [preregistration](preregistration.json) and [summary](summary.json).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
args=(/tmp/x136-assets /tmp/x136-out/receipt.json /tmp/x137-out/receipt.json /tmp/x136-out/scores.json)
python -m tools.x139_run "${args[@]}" /tmp/x139-out
python -m tools.x139_audit "${args[@]}" /tmp/x139-out
python -m tools.x139_run "${args[@]}" /tmp/x139-repeat
cmp /tmp/x139-out/receipt.json /tmp/x139-repeat/receipt.json
```

Candidate 32.459s incl 26.903s fresh schema embedding; fit 8.49ms, prediction 2.76ms over 1024 entries. Peak RSS 516608 KiB. Repeat 29.957s, audit 3.712s; exact receipt. First failed candidate attempt (see [preflight](preflight.md)) cost approximately 28.802s and emitted no result; counted separately, no gate changed. Audit independently reconstructs all 1024 case/feature/outcome rows, checks MAP gradient and inverse Hessian, posterior scores and thresholds, rejects six corruptions; does not rerun model embeddings. No source text or raw output redistributed. No tool calls, real actions, power or energy measurement.

Next: calibrated retrieval and uncertainty-aware clarification, not simply a more elaborate head. Compare distributions under held-out schema shifts and test full task utility independently.
