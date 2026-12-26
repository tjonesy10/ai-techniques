# X144: Fast QJL improves operator storage, but variance matters

**Negative uniform quality gate.** Independently tested the two structured estimators from [Fast QJL](https://arxiv.org/html/2610.16289v1) for fixed synthetic vectors, two head dimensions, three sketch widths each, 256 shared random operators per shape. Compared dense independent Gaussian QJL, naive RHT, Gaussian-Hadamard prototype, D-FQJL (sigma=1) and P-FQJL. The reference actually packs m sign bits per key with one norm, unpacks before NumPy arithmetic, leaves values uncompressed. This tests direct key sketches, not TurboQuant residual correction, learned model activations or GPU serving.

| Shape d,m | Dense dot RMSE | D-FQJL RMSE | P-FQJL RMSE | Dense / P-FQJL mean softmax TV | P-FQJL all gates |
| --- | ---: | ---: | ---: | ---: | --- |
| 64,16 | .254 | .439 | .270 | .466 / .467 | pass |
| 64,32 | .186 | .299 | .206 | .374 / .391 | pass |
| 64,64 | .128 | .243 | .173 | .305 / .338 | fail |
| 128,32 | .186 | .293 | .199 | .525 / .525 | pass |
| 128,64 | .127 | .224 | .150 | .447 / .478 | fail |
| 128,128 | .094 | .170 | .117 | .371 / .418 | fail |

Both fast estimators pass the registered empirical mean-bias and shared-operator-storage checks in all six shapes. D-FQJL fails matched RMSE, TV and top-key gates in all six; P-FQJL passes all gates at three of six shapes. At d=m=128, P-FQJL uses 3,200 B for the operator versus dense 131,072 B (97.56% less), but dot RMSE is 25% higher, softmax TV 0.418 vs 0.371 and top-key agreement 41.5% vs 43.2% (across the three fixed cohorts and 256 seeds). This illustrates how an unbiased dot-product estimator can be a poor attention approximation. Dense direct 1-bit sketches are also lossy. The adversarial single-coordinate test yields fixed +0.2533 bias for naive RHT, while the shared Gaussian-diagonal prototype remains high variance with more sketch coordinates. Both support the paper's distinction between direction bias and row dependence; this is not a proof of concentration.

Measured total candidate reference time 4.132s; exact repeat 3.935s, peak 26,696 KiB. Dense arm scoring 0.244s versus P-FQJL 0.866s (excluding paired operator generation/JSON I/O); fast transform's asymptotic complexity does not give measured CPU acceleration at these small dimensions in this implementation. Both candidates have the same m-bit per-key payload plus 64-bit norm. The operation generates all paired random operators jointly and stores only arm-specific representations when counting operator bytes; peak RSS is complete reference, not a standalone arm peak.

## Independent verification

7,680 receipt rows (6 shapes × 256 seeds × 5 arms), each four dot estimates and 96 logits = 768,000 estimates, reproduced using explicit Sylvester matrices rather than FWHT. Audit reconstructs zero-key case, operator and key payload, exact softmax, output and gates; rejects six corrupted receipts. Repeat entire receipt byte-identical SHA256 `a2179c2bad15c3eb156a93a0d1e9a73f7f4aafe8131558af4afa23367e9db247`. [Full aggregate metrics](summary.json) include by-cohort softmax TV and relative attention output error.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x144_run /tmp/x144-out
python -m tools.x144_audit /tmp/x144-out/receipt.jsonl
python -m tools.x144_run /tmp/x144-repeat
sha256sum /tmp/x144-{out,repeat}/receipt.jsonl
```

[Preregistered protocol](../../docs/fast-qjl-protocol.md) and [frozen registration](preregistration.json). Next: use actual frozen Q/K/V traces and TurboQuant-style residual correction instead of only direct one-bit key sketches, compare exact output error at matched bit budget and per-head shape, then consider a native fused kernel only if useful. Do not equate operator compression with complete cache compression or measured GPU savings. No model inference, deployment or power measurement.
