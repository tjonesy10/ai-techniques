# Inkling Thinkingless: directional edits and sampling reliability

## Source and verified artifact

The maintainer supplied [Ash-Eriga's model card](https://huggingface.co/Ash-Eriga/Inkling-2-Mini-Thinkingless/blob/96a512d68c85ebf5adeff07197b2cfc09f5cfb5d/README.md) on December 28 UTC. The author fits a state-conditioned, rank-one weight update in five BF16 attention output projections (layers 0, 11, 12, 16, 17), targeting later loop states, with no gradient training. This is **not** a frozen-weight intervention if merged, nor is it equivalent to altering effort or reducing recurrence passes. Base checkpoint approximately 20 GB. The corresponding [GGUF release](https://huggingface.co/Ash-Eriga/Inkling-2-Mini-Thinkingless-GGUF/tree/aa4c6548d0b6da0ad8a0d250276aebd72308116c) offers merged variants down to 12,081,270,368 bytes (IQ3_XS), too large for our 9.7 GiB host, but also a standalone adapter and matched control, each 108,512 bytes.

Downloaded both pinned GGUF adapters (not the models) and independently parsed their headers and factors with standard Python. Each contains ten F32 tensors, with input/output factors of shapes 3072×1 and 1×2304 at each of the five target layers, alpha 8. All five input factors are bit-identical between intervention/control; output norm ratios differ from unity by at most 2e-9 and absolute cosine is below 5e-10. The scaled update norms match the model-card metadata. This verifies the intended mathematical control, **not** runtime compatibility, output quality, or pass-specific effects. Reproduce with `python tools/inspect_inkling_thinkingless.py /path/to/adapters`; [hashed receipt](../resources/inkling-thinkingless/adapter-audit.json). Retrieve the two files from the pinned GGUF repository's adapters directory.

## Reported quality and cost

The reported Tinker evaluations use F32 adapters, six effort settings, a single seed, 64K output cap, 198 GPQA and 175 LiveCodeBench v6 questions. Merged BF16 and GGUF builds were not separately benchmarked in this report.

| Effort | Combined correct base → edit /373 | Total generated tokens base → edit | Incomplete count |
|---|---:|---:|---:|
| minimal | 280 → 291 | 2.56M → 1.62M | 7 → 1 |
| low | 284 → 278 | 2.75M → 1.67M | 10 → 2 |
| medium | 303 → 303 | 4.84M → 3.17M | 26 → 9 |
| high | 306 → 310 | 6.63M → 5.17M | 32 → 20 |
| xhigh | 298 → 315 | 7.49M → 5.82M | 40 → 25 |
| none | 303 → 281 | 4.93M → 3.18M | 25 → 12 |

At high, orthogonal control: 303 correct, 6.79M tokens. The edit reduces tokens per correct from roughly 21.7K to 16.7K using rounded totals, an apparent 23% improvement; accuracy difference at high not significant per author. At xhigh, strict GPQA improves 82.83% to 87.88% with paired p=.0129; LCB 76.57% to 80.57%, p=.167. At low and none accuracy actually falls, contrary to an unconditional same-effort dominance interpretation. Effort none is not disabling thinking; this agrees with [X274](inkling-final-channel.md). Tokens are not elapsed time or energy.

## Test decision

Prefer a paired same-weight experiment with the existing IQ1_S base (X271), if a pinned llama.cpp build can apply both GGUF adapters to its attention projections. Verify loading and adapter scaling, checksum base and both adapters; do not load an edited checkpoint and then apply the edit again. Test base/orthogonal/target with identical prompts and decoding. Freeze text/code and clarification tasks, sampling seeds, output limits, exact scoring and all failures before inference. Include the cheap direct-answer and exact-verifier baselines, plus longer native reasoning on a small subset to distinguish overthinking from truncation. Count all seeds, no-final answers, wrong actions, abstentions, accepted task fraction, CPU per success and memory; compare paired per-item results, not an average of cherry-picked efforts. Evaluate safety and utility separately; no test of removing safeguards. The highly quantized IQ1_S may distort state selectivity; any null result is limited to that backend. The original source review did not run inference. Subsequent [X416 paired experiment](../runs/X416-dev-001/README.md) successfully loaded both adapters and completed all 72 samples; the primary gate failed (no native final within 24 tokens in any arm). Forced final-role answers improved 9/12 base to 11/12 target (control 10/12); exploratory only.
