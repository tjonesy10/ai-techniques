# X79: CPU weight quantization versus FP16 on a pinned small model

This protocol is frozen before any quality, latency or memory measurement for X79.

## Question

Does post-training weight quantization of a pinned 0.5B instruct model reduce model bytes, peak RSS or decode latency on CPU without an unacceptable perplexity increase versus the same checkpoint in FP16?

This is a local GGUF comparison, not a reproduction of GPTQ, AWQ or LLM.int8 GPU papers. Those source methods remain unreproduced.

## Pinned artifacts

- Model repo: `Qwen/Qwen2.5-0.5B-Instruct-GGUF` revision `9217f5db79a29953eb74d5343926648285ec7e67`
- FP16: `qwen2.5-0.5b-instruct-fp16.gguf` SHA-256 `8e0ae26000627ed62de0e78e41860af70094558b9d2913385c842a6aa06cf3fc` (1,266,425,696 bytes)
- Q8_0: `qwen2.5-0.5b-instruct-q8_0.gguf` SHA-256 `ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e` (675,710,816 bytes)
- Q4_K_M: `qwen2.5-0.5b-instruct-q4_k_m.gguf` SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db` (491,400,032 bytes)
- Runtime: llama.cpp `b13708` from the existing pinned tarball
- Quality corpus: WikiText-2 raw test, `Salesforce/wikitext` revision `b08601e04326c79dfdd32d625aee71d232d685c3`, file `wikitext-2-raw-v1/test-00000-of-00001.parquet`

Do not commit model weights or WikiText text.

## Splits

- Development smoke: first two perplexity chunks of WikiText-2 raw **validation**. Used only to confirm the binary runs. No threshold is fit.
- Held-out quality: WikiText-2 raw **test**, `--chunks 8` with llama-perplexity defaults otherwise. The test text is not used to choose quantization format.

## Metrics

Primary quality metric: held-out perplexity, lower is better.

Secondary measured costs: model file bytes, peak RSS, llama-bench prompt-processing and token-generation tokens/s (`-p 128 -n 32 -r 3 -t 4`).

Energy: wall joules remain `null`. If RAPL package counters are readable, record them as chip telemetry, not wall energy. Do not convert TDP, tokens or price to watts.

## Baseline

The same pinned checkpoint in FP16, same runtime, threads, prompt and generation lengths.

## Success threshold

Q4_K_M is accepted as a quality-preserving compression only if held-out perplexity is at most **1.05 × FP16 perplexity** and file bytes are strictly smaller. Q8_0 is reported with the same rule. Failure of the quality rule is a valid result. No format is promoted from a development smoke.

## Analysis plan

1. Verify every model hash before inference.
2. Run FP16, then Q8_0, then Q4_K_M. One model in memory at a time.
3. Record perplexity, elapsed, peak RSS and llama-bench JSON.
4. Independently re-read the perplexity logs and recompute the 1.05 threshold test.
5. Repeat Q4_K_M perplexity once. Absolute difference above 0.05 perplexity is reported as instability, not averaged away.

## Stop

Stop if a hash mismatches, the runtime cannot load a pinned file, or the held-out corpus hash cannot be recorded. Keep partial logs.
