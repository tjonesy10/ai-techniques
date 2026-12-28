# nano-inkling: loop-aware heterogeneous inference
Reviewed 2026-12-28. [Upstream](https://github.com/brillard1/nano-inkling), tree `b1e09660248634bd902e74192e5a97482ec736f7`, version 0.1.0. MIT license; reviewed LICENSE and package metadata, not executed. The model and optional drafter have separate terms and checkpoints.

## Why it matters

This is an implementation of the particular model already used in X271–X275/X427, not another proposed backbone. It is a credible candidate for the GPU worker when approved hardware is available. Its principal innovations combine actual bounded local attention storage, expert placement across memory tiers, host-file mapping, measured prefill scheduling and verified speculative generation. It is not a replacement for our existing CPU-only GGUF runner.

## Source inspection

- [Configuration](https://github.com/brillard1/nano-inkling/blob/main/nano_inkling/config.py), blob `e7f82880761891e47dcc06b62a86bea0d0b1052d`: 24 distinct layers, 6 prelude + 3 × 12 core + 6 coda visits = 48; 8/128 experts selected per token per visit under default configuration. Each visit has separate cache state even when weights are reused.
- [Cache reference](https://github.com/brillard1/nano-inkling/blob/main/nano_inkling/reference.py), blob `255cf0ab1726b97deb9c92144949124a8b62a9b9`: 40 local visits allocate at most min(context, 1024+64) slots, 8 global visits allocate full context; explicit key/value rings, per-visit convolution state and rollback support. Optional FP8 is for **global visits only**, with a FP32 scale per head/token for each K and V; local cache remains BF16. For batch 1, default eight KV heads × 128 dimensions, theoretical BF16 KV at 1,048,576 positions is ~32.17 GiB vs 192 GiB if all 48 visits retain full history; FP8 global KV with scales is ~16.67 GiB. These are allocation estimates, not measured peak RAM or quality. At short contexts the FP8 savings are smaller.
- [CPU experts](https://github.com/brillard1/nano-inkling/blob/main/nano_inkling/cpu_experts.py), blob `e0542325e08ba683d055d17dfaf192f8e72adb9a`: maps checkpoint read-only; supports copying as alternative; GPU placement greedily maximizes bundled observed routing counts per byte. README says counts reflect repeated visits; code consumes the supplied counts rather than applying a second explicit 3× multiplier. Reproduce counts on target-domain data before drawing general conclusions. Core-first and reverse-layer placement are available comparison arms. Nonresident prefill experts are split between CPU and GPU staging using measured fixed/row CPU and transfer costs; an approximate makespan heuristic, not an optimal scheduler proof.
- [Speculative decoder](https://github.com/brillard1/nano-inkling/blob/main/nano_inkling/speculative.py), blob `902265bdd4a136e6557e5664708156eefd547f92`: target verification and greedy acceptance/commit, reference conv-state rollback; confidence can choose shorter verification lengths. Test equivalence under actual precision and ring wrap rather than taking source comments as proof. Greedy output equality does not establish distributional sampling equivalence.
- [Session](https://github.com/brillard1/nano-inkling/blob/main/nano_inkling/session.py), blob `7910a4d479728326710b0e5c87860b9991909aee`: explicitly requires CUDA. GPU budget below ~27 GB + KV uses CPU experts; minimum setting ~3 GB CUDA VRAM plus host RAM. CPU path needs x86 SIMD support, not a CPU-only mode. Auto speculative decoding is off in CPU-expert mode; explicitly enabling it requires at least 16 GB limit and a drafter. Target pinned by download helper to thinkingmachines/Inkling-2-Mini `5703cc202c340ac1bfcaa761345d5fd4cfc1d21c`, drafter intuit/Inkling-2-Mini-dspark `35d4bae4291d95dda9170c02b970c7d999baea06`. Local lookup can fall back to main; pass explicit immutable paths for reproducible runs. Package pins torch 2.14.1 and Triton 3.8.0.

## Author-reported measurements (not independently verified)

[README](https://github.com/brillard1/nano-inkling/blob/main/README.md), blob `8a7448df1e6cffc7edf89edb091dd4379b903829`, reports wall time for 256 generated tokens including prefill, 16-bit KV across implementations:

| Configuration | Prompt | nano-inkling | llama.cpp | Strata | vLLM |
|---|---:|---:|---:|---:|---:|
| A4000, 4 GB GPU limit | 1k | 28.9 s | 42.6 s | 53.3 s | OOM |
| A100, 8 GB GPU limit | 8k | 8.9 s | 17.7 s | 25.3 s | OOM |
| H100, 80 GB | 1k | 0.76 s | 1.66 s | 1.74 s | 0.74 s |
| H100, 80 GB | 128k | 11.2 s | 96.8 s | 45.6 s | 13.3 s |
| H100, 80 GB | 1M | 242 s | 5554 s | 1320 s | OOM |

Author reports 18 GiB peak host RAM at 8 GB GPU budget versus 36 GiB for llama.cpp and Strata, and 32 GiB KV at 1M. These GPU limits on datacenter GPUs are not performance predictions for a retail 8 GB card. Comparison precision, CPU bandwidth, checkpoint and task quality should be matched and documented. FP8 quality claim is author-reported, not our verified result. Repository tree has no dedicated test/benchmark directory; reference implementation supports independent parity checks.

## Proposed adoption and experiment

1. Keep existing GGUF CPU backend. Current cloud coordinator has no CUDA GPU and ~10 GB RAM; the user's Intel Arc is not NVIDIA CUDA. No install, download, rental or paid workload initiated.
2. Before CUDA testing, verify dependency security and checkpoint terms; freeze target/drafter hashes, package tree, driver, GPU/CPU/RAM and exact prompts. Start with spec off and BF16 KV, compare original reference engine and optimized engine; test per-position logits, greedy outputs, prompts exceeding 1024, wrap, changed batch/length, role channels and EOS; compare rejection and accepted-prefix replay against direct target decoding. Test near ring slack and position 1,048,576 only if supported by budget. Do not assert equivalence if precision changes.
3. Within each viable hardware budget, compare frequency placement vs core-only and reverse-layer, matched resident weight bytes; collect target-domain per-visit counts, use separate calibration and test sets. CPU-side trace replay can evaluate placement policy without downloading weights. Compare fixed GPU staging vs measured split, then FP8 global cache and speculative verify separately and combined. Record actual prefill, decode, peak process RAM/VRAM, bytes transferred, output parity/task success and cost per correct accepted outcome. Power measurement remains deferred.
4. Include the same frozen text/tool-use evaluation used for Dory and Inkling, plus long-context evidence recall, not just throughput. An 8 GB cap is only useful if host memory and output quality also fit. Prefer the simplest verified configuration at each budget.
5. Independent Rust/formal verification opportunity: model visit identity, per-visit ring and accepted-prefix transaction invariant (global positions, no overwrite of live prefix, tentative state rollback); verify a small reference model before kernels, property-test against a plain append-only oracle. This is a separate systems experiment; no claim of proof of upstream numerical kernels.
