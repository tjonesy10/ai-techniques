# Fast QJL: fast structured projection for key-cache compression

Primary source: Korakitis and Nakos, [Fast Quantized Johnson–Lindenstrauss Transforms, v1](https://arxiv.org/html/2610.16289v1) (12 October 2026). Maintainer supplied a detailed lead. Reviewed §§2–6, definitions, algorithms and theorem statements. This is a mathematical manuscript, not demonstrated CUDA performance.

Let H be normalized Walsh–Hadamard, d a power of two, I a random subset of m ≤ d coordinates, g iid standard Gaussian, and s iid random signs. The base transform is T = sqrt(d) S_I H diag(g) H diag(s). The unbiased estimate for fixed q,k uses sqrt(pi/2) ||k|| (Tq · sign(Tk))/m. A Gaussian diagonal alone has correct marginal distributions but potentially nonvanishing variance on coordinate-sparse inputs; the initial mixing addresses that issue. These are shared transforms, not independent rows.

- D-FQJL adds independent per-key Gaussian dither to Tk scaled by sigma ||k||. Its estimator **also** multiplies by sqrt(1+sigma²); omitting that factor attenuates the mean. The concentration bound includes sigma-dependent and logarithmic factors.
- P-FQJL inserts a shared random permutation between the first mixing and the Gaussian diagonal. The permutation improves the covariance argument, not the expectation itself. The formal bound includes both lower and upper restrictions on m; the asymptotic theorem is not an unconditional guarantee at 64/128 dimensions.
- A single randomized Hadamard (no Gaussian diagonal) is a useful fast but potentially biased comparator. Dense independent Gaussian QJL is the reference. For either structured method the key stores m bits plus its norm; the query projection is unquantized. Values remain unchanged. Shared state scales with d+m and the cost of one query is O(d log d+nm) for n existing keys.

**Key distinction:** expectation is over the random operator (and dither, when used), for fixed input vectors. It is not exact scores for one fixed operator or unbiased softmax probabilities. A nonlinear softmax can distort attention even if every logit is unbiased; autoregressive errors can compound. No actual fused GPU timing, register occupancy, end-to-end language quality or 0.01 ms measurement is reported in this paper. The proposed CUDA design is plausible but requires separate profiling. Packed cache bytes, per-vector norm, codebook and shared operator, values, temporary buffers and actual hardware time count separately. With m=d=128 and FP16 norm, key payload is 18 B versus 256 B, but the full FP16 KV pair is 274 B versus 512 B before operator or allocator overhead (about 1.87×). Do not report 14× for the full cache.

## Next experimental ladder

1. Independent CPU mathematical reference: exact dot products vs dense QJL, bare RHT, Gaussian-Hadamard base, D-FQJL and P-FQJL; multiple shared transforms, sparse and dense keys, high norms, fixed and random layouts. Compare matched m, bias, standard error, tails, top-key agreement, softmax distortion and attention output, not just average dot-product error. Check FWHT against dense H and independently rebuild estimators; explicit zero-key and corrupt-record controls.
2. Repeat with frozen real model Q/K/V snapshots at d=64/128, separately characterize pre/post-RoPE distributions and short/long contexts. Compare direct sketch vs residual sketch with a fixed scalar base; native quantized attention only after correctness gates. X143 is only a reconstruction-based precision reference and does not test these estimators.
3. Real same-model generation evaluation and peak working-set accounting before hardware-specific implementation. GPU claims require measured kernel and end-to-end latency, with the value cache held fixed or reported separately. A bias test must not be read as proof of reliable memory; protect exact source recall and reasoning with an external verifiable layer.

No power measurement or CUDA benchmark in this review.

Registered CPU estimator study: [X144 protocol](fast-qjl-protocol.md).

Next registered study: [X145 residual key sketches on real attention traces](residual-key-sketch-protocol.md).
