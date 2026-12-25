# X92 development run: distributional returns

**Registered gate: failed overall.** Registered joint gate failed: at 16384 episodes, mild histogram mean 5.00 (65.04% of mean learner), lower-tail 5.00 vs -1.02 mean and -1.08 penalty; severe histogram mean 5.15 (61.55% of mean learner), lower-tail 4.82 vs -10.66 mean and -9.97 penalty. Severe tail estimation error 20.27 at 256 episodes and 0.22 at 16384; 3/8 severe seeds still below tail-optimal 5. Always-conservative policy is the simpler privileged tail oracle. A different objective changes decisions, not proof of general learning improvement.

| Mix | Episodes | Mean policy tail | Penalty policy tail | Histogram tail | Histogram mean | Histogram tail error |
|---|---:|---:|---:|---:|---:|---:|
| mild | 256 | -1.348 | -1.259 | -0.333 | 6.833 | 8.567 |
| mild | 1024 | -1.173 | -1.251 | 3.029 | 5.662 | 2.268 |
| mild | 4096 | -1.083 | -1.110 | 4.940 | 5.005 | 0.060 |
| mild | 16384 | -1.016 | -1.075 | 5.000 | 5.000 | 0.000 |
| severe | 256 | -10.048 | -10.048 | -9.990 | 8.092 | 20.272 |
| severe | 1024 | -9.813 | -9.411 | -4.676 | 7.577 | 12.817 |
| severe | 4096 | -10.468 | -9.570 | 2.120 | 6.345 | 3.715 |
| severe | 16384 | -10.662 | -9.973 | 4.822 | 5.151 | 0.219 |

Tail = average across contexts and seeds of exact lower 10% expected return, higher is better. Error = mean absolute difference between the selected policy's empirical and exact tail. Severe selected histograms especially overoptimistic at small budgets; seeing no loss in a few samples is not proof of no risk. At final severe budget the tail optimum is 5, and five of eight seed averages reach it. Exact always-conservative route 0 (policy 0) yields constant 5 in every context, a post-run privileged sanity baseline. It outperforms the learned histogram on the primary tail metric in severe, while losing 0.151 mean; if the known fixed choice satisfies the actual task, no learning is needed. Mean and penalty optimize different scores; this is not a same-objective superiority claim.

## Verification and reproduction

Protocol frozen at 31e5b72f8b1b8fbf04d042967a47f44992a6c547; candidate and independent audit ef1cc769d7bfccbe2d26169526d199f1e7acd690. The audit regenerates the RNG draws independently, constructs sorted trajectory outcomes, computes lower tail by fractional sample rank rather than histogram accumulation, and enumerates all 100x100 environmental draws per context/policy. It checks all 512 checkpoint rows, 4096 policy scores and 1536 selected decisions, including rejection of five corrupted receipts. Candidate output is byte-identical on rerun. Reproduction (Python standard library):

```sh
python tools/distributional_returns.py /tmp/x92-raw.json
python tools/distributional_returns_audit.py /tmp/x92-raw.json /tmp/x92-summary.json
base64 -d runs/X92-dev-001/raw.json.gz.b64 | gzip -d > /tmp/x92-reference.json
cmp /tmp/x92-raw.json /tmp/x92-reference.json
```

Measured CPU-host elapsed times: 0.315s candidate, 1.267s audit, 0.265s repeat. Cumulative peak child RSS 11928 KiB (not per-method). 262144 distinct logged two-action episodes (524288 actions); shared across objectives. A histogram requires a count per observed support value, mean/penalty only count, sum and negative count. This implementation derives all objectives from the same histogram, so separate runtime/storage savings are not measured. Exact audit enumerates 1280000 possible outcomes, not additional training. No measured energy, price or deployment cost.

## Scope and next work

Authored two-stage finite workflow, balanced offline Monte Carlo direct policy evaluation of only eight contingent policies per context; no distributional Bellman backup, deep function approximation, external heldout data or online exploration safety. Oracle knows the environment. CVaR averaged over contexts is not population CVaR. Negative-rate penalty arbitrary and not optimized. A supplied always-conservative policy matches exact tail optimum at mean 5; learned histogram not necessary when this is known. Training trajectory counts shared, not multiplied by three methods; tail calibration is selection-dependent; no power measurement.

Next: use externally sourced benign sequential tasks with verified terminal return distributions, compare fixed cautious rule and calibrated risk-aware policy at matched actual compute; distinguish uncertainty about estimated tails from outcome randomness. Do not tune X92 after observing its outcomes. 
