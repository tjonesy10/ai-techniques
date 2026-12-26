# X145: real model attention rejects simple residual sketch

**Negative for all three residual arms.** Captured 162 genuine post-RoPE Q/K/V head traces from frozen SmolLM2-135M-Instruct on six X143 text histories at prefix lengths 128, 512, 1024, layers 0/14/29 and query heads 0/3/6. The native attention and pre-output-projection vector checks max discrepancies were 3.59e-7 and 2.36e-6. Quantization uses fixed approximate normal scalar centers and normalized Hadamard rotation, actual packed indices, FP32 norm, plus optional residual sign sketch and residual FP32 norm. This is a TurboQuant-inspired reference, **not** the original optimized analytical codebook, an actual TurboQuant serving implementation, or a generation benchmark.

Mean over the nine equally sized length/layer strata (144 cases per arm per stratum):

| Key representation | Bytes/key | Softmax TV (lower better) | Top-key agreement | Relative attention output L2 |
|---|---:|---:|---:|---:|
| 2-bit scalar | 20 | .2764 | 64.7% | .4772 |
| 3-bit scalar | 28 | .1489 | 76.7% | .2350 |
| 4-bit scalar | 36 | .0902 | 84.0% | .1390 |
| 2-bit + dense QJL residual | 32 | .3607 | 48.9% | .6953 |
| 2-bit + D-FQJL residual | 32 | .5457 | 27.5% | 1.1640 |
| 2-bit + P-FQJL residual | 32 | .4108 | 44.1% | .7997 |

All residual variants fail all nine matched-quality strata; they even worsen mean softmax distortion versus 2-bit scalar alone in every stratum. They pass the per-key byte requirement (32/28 = 1.143), but the additional scalar makes nominal 3-bit storage a misleading budget comparison. Four-bit scalar is the best of these reference arms but itself passes no full absolute-fidelity strata. A dot-product estimate can be unbiased while introducing too much variance for softmax. P-FQJL had lower distortion than D-FQJL, but not enough to promote either. This does not disprove original TurboQuant's performance: codebook calibration, true rotation distribution, outlier allocation, model/head characteristics and choice of residual sketch dimension matter; do not tune against these nine strata.

Measured capture 18.458s (peak 1,270,724 KiB); score 23.424s (43,592 KiB), repeat 21.390s (43,620 KiB). Scoring peak is a separate reference process; not whole-model compressed-cache RAM. See [aggregate results](summary.json) for all strata and per-arm reference timing. Native FP32 model capture remains separate.

Independent audit: 7,776 score rows (162 head cases × 8 seeds × 6 arms) reconstructed using explicit dense Hadamard matrices and midpoint-bin lookup, independent exact attention metrics and storage census, six corruption controls rejected. Exact repeat excluding timings, semantic SHA256 `ba1cbea543b92b2fbae9718266f2f5962c9be5603df629252f7dffe43a0a2430`. Trace manifest `4a51d05affc872b4a25f1dea68336a25b618b9975a0a2ef81d361e5635a055a3`. Model/source hashes verified; activations and source text retained only in local experiment files.

```sh
# Use the pinned model and regenerated X143 cases from its report.
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m tools.x145_capture MODEL X143_CASES /tmp/x145-traces
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x145_run /tmp/x145-traces /tmp/x145-out
python -m tools.x145_audit /tmp/x145-traces X143_CASES /tmp/x145-out/receipt.jsonl
python -m tools.x145_run /tmp/x145-traces /tmp/x145-repeat
```

[Preregistered protocol](../../docs/residual-key-sketch-protocol.md). Next: reproduce exact original codebook and per-layer/offset-aware quantizer on new held-out traces or use real native supported kernels, rather than claiming this simple residual sketch is deployable. Separately pursue deadline-aware memory layout simulation and native low-bit weight models. No watts.
