# KV-cache research resources and validation plan

Maintainer supplied four complementary discovery and implementation resources on December 26, 2026. Inspected source revisions below; no dependency installation, benchmark execution or inference performed during registration.

| Resource | Pinned source and purpose | Limits |
|---|---|---|
| [Awesome-LLM-KV-Cache](https://github.com/Zefan-Cai/Awesome-LLM-KV-Cache/tree/2dce17f6bbc0ef5f6159d8841f0d47dc129d5fad) | Bibliography, checked Dec 26; maps eviction, merging, query-dependent selection, layer sharing, quantization, retrieval and system research. A lexical scan found 61 distinct syntactically valid arXiv IDs in dated entries, of which 60 were absent by exact ID from our pre-existing ledgers and one was a discovery (TALA). | Not 61 verified papers or absent mechanisms. Validate ID, title, version, source, code/license and experimental conditions individually; link rather than copy bibliography. |
| [KVCache-Factory](https://github.com/Zefan-Cai/KVCache-Factory/tree/68cd9551a63fedf362ddb0edb008badd04c24996) | MIT source; common runner for FullKV, StreamingLLM, SnapKV, H2O, PyramidKV, AdaKV, HeadKV, Quest, quantizers and other approaches. LongBench, needle retrieval and RULER runners. | Main runtime documented for Llama/Mistral, transformers 4.44.2. Some methods narrower or FlashAttention-only (e.g. HeadInfer). Inspect runner and tests; head-wise offload is lossless placement, not compression. Do not assume newer checkpoints work. |
| [LMCache](https://github.com/LMCache/LMCache/tree/04f6f001c16428108db2de019562a505cfa61904) | Apache-2.0 source; standalone multiprocess cache serving, prefix and CacheBlend reuse, host/disk/remote tiers, transfers and instrumentation. Useful matched serving benchmark in [benchmark guide](https://github.com/LMCache/LMCache/blob/04f6f001c16428108db2de019562a505cfa61904/docs/source/getting_started/benchmarking.rst). | Example uses Qwen3-8B and substantial host RAM (66 GB L1), not a small CPU-ready system. Security design says authentication disabled without configured credentials, default insecure gRPC unencrypted; keep tests local with synthetic data. Tenant salt is not by itself proof of authorization. |
| [Zefan Cai research](https://zefancai.com/research/) | Author-maintained catalog accessed Dec 26; useful for latent and looped computation, cache surgery, test-time learning and belief memory. | Publication labels include 2027 venues; verify primary version and publication status separately. Prefer text research to multimodal work. |

An additional maintainer-provided implementation, [HorizonKV](horizonkv-review.md), explores query-dependent SSD-backed attention and persistent session reuse. Its reported hardware results have been inspected, and a static selection counterexample and receipt audit are included.

## Five primary paper reviews

These are selected version-specific author findings, not independently reproduced.

| Paper | Mechanism and finding | Main experimental caution |
|---|---|---|
| [MOSAIC v1](https://arxiv.org/abs/2610.25431v1) | Offline joint search over eviction budgets across decoder layers. Authors report 146 of 154 comparisons favoring nonuniform allocation and up to 4× lower cache at matched scores. | Calibration/search cost 9–40 GPU-hours; target selections and reported scores share benchmark examples in stages 2/4. Recheck with strict held-out split and cheap heuristics. |
| [StrideKV v2](https://arxiv.org/abs/2612.35527v2) | Batch-synchronized stride-2 reuse of query-selected KV working sets; authors report 34.4–66% throughput gains versus per-step retrieval at 60K–244K context. Four-model RULER-128K average score within 0.60 pp. | Full KV stays in host memory; not batch-one/edge or total-memory savings. Test changes in retrieval target, batch size and long generation. [Code lead](https://github.com/iPPLab/StrideKV). |
| [TALA v2](https://arxiv.org/abs/2611.39694v2) | Shared token latents across model depth and recurrent passes; reported roughly 12× lower cache at 450M scale compared with vanilla looped attention; 1.2B training loss matches looped MLA at 46.7% fewer training FLOPs at matched KV budget. | Novel trained architecture, not drop-in post-training KV compression; training FLOPs are not inference speed. [Code lead](https://github.com/ddshif/TALA). |
| [Cache-Craft v1](https://arxiv.org/abs/2502.15734v1) | Reuses non-prefix RAG chunk states with correction and partial recomputation. Authors report 51% lower redundant computation versus prefix caching and 1.6× throughput in studied continuous batching. | Partial recomputation can degrade quality; changed surrounding tokens change causal states. Do not equate chunk-ID matches with exact full-context reuse. |
| [SCBench v2](https://arxiv.org/abs/2412.10319v2) | Twelve shared-context tasks across multi-turn and multi-request inference. Authors find compression selected for an early query can harm subsequent-turn retrieval. | Multi-turn setting supplies reference previous answers rather than propagating generated mistakes. Supplement with long-running agent checks and changed policies/versions. |

The author catalog also leads to [Loopback Transformer](https://arxiv.org/abs/2611.07226), [Universal Test-Time Training](https://arxiv.org/abs/2610.05484), Last Layer Key-Value Cache is All You Need (OpenReview link requires verification), and [EBM v2](https://arxiv.org/abs/2612.06712v2). EBM v1 already has a ledger record; review v2 changes rather than duplicate the original author report. These leads complement the [looped-transformer](looped-transformers.md) and world-model tracks rather than count as new validated findings.

## Experiment sequence

1. **Correctness first:** compare exact full recomputation, exact prefix reuse, and approximate non-prefix reuse. Use repeated prompts with controlled reordered chunks, revised facts, identical text under changed prefix, new session/tenant, model/tokenizer/position/precision changes, and query changes. Assert exact output/logit tolerance with a frozen reference and explicit provenance. Use synthetic text only; fail closed on incompatible or missing identity. Model weights and authoritative external memory are separate.
2. **Compression:** at matched total bytes, compare FullKV and a fixed sliding window against layer-budget or query-aware policies using compatible pinned checkpoints. Measure complete host/device footprint inclusive of indices/scales, workspace and transfer; measure exact answers, abstention, valid evidence and per-session follow-ups. Calibrate only on disjoint data. A CPU trace replay is a mechanism proxy, not a GPU throughput test.
3. **Serving:** first reproduce the same-workload native vLLM versus LMCache prefix-cache experiment with cold/warm state and equal RAM/device/concurrency/precision budgets. Use the smallest compatible checkpoint, after hardware and dependency verification. Compare no reuse, native prefix, offloaded prefix, and optional CacheBlend separately. Record complete host plus device footprint, disk, transfer volume, TTFT, inter-token latency, throughput, accepted outcomes and restart behavior. No exposed services or privileged credentials.
4. **Composition:** only after single-mechanism checks, combine compression, tiered reuse and recurrence. Include a full-state independent reference and cost of calibration and failed tasks; stop if correctness or scope isolation fails. Power measurement remains deferred.

The key question is not just which cache is smallest or fastest, but which preserves independently verified text-task capability over changing queries and long-lived sessions at the lowest complete cost.

## RIVUS: source-side coalescing and deadline-paced remote prefix reuse

[Zhu et al., RIVUS v1](https://arxiv.org/abs/2612.40458v1), §§3–5. Unlike a quantizer, this is a distributed **movement and placement** system. Source CPU gathers scattered per-layer pages into cache-resident chunks, NIC streams them directly to a compact GPU ring, and a fused GPU write scatters them just before consumption. Source-side readiness/slot-free fences avoid early reuse. Unlike staged full-prefix fetch, later transfers overlap earlier prefill layers. Source-side egress pacing arbitrates prefix loads, prefill-to-decode transfer and low-priority offload. Algorithm 1 estimates the minimum constant rate as the maximum cumulative bytes / (preceding compute time + tolerance) across layer boundaries (reverse suffix sweep for PD); authors use 10 ms tolerance and 1.3 margin. Finite 3–4 layer ring limits lookahead. Pinned prefix blocks and global leaf-only eviction prevent orphaned suffixes across nodes.

**Measured scope:** four machines, each 8×H200, 1.8 TiB host DRAM, 96 CPU cores, eight 400 Gb/s NICs; FP8 KV, TP8, SGLang 0.5.22. 196.3–200 GB/s fragmented coalesced vs contiguous 216.3 GB/s. GLM 16K–128K cached, 2K–8K fresh tokens: 0.3–4.8% overhead vs HBM-resident prefill (95.4–99.7% inverse latency); at 16K prefix and 128–256 fresh tokens, 40.5–52.2% overhead. Isolated data-plane excludes 9.4–23.2ms metadata lookup; end-to-end includes it. Max 19.9× lower TTFT (GLM RAG), 3.13× more throughput (DeepSeek RAG); Agent GLM 1.46× vs Mooncake, 2.08× vs LMCache, 2.47× vs FlexKV at 1.0–1.2s TTFT. Not universal speedups. Full median TTFT 1.12s, no streaming 1.78, no global control 1.58, no pacing 1.34; local eviction wasted 22.4% of capacity by orphaning suffixes. Extra 56 CPU workers and 96 MiB host rings per node; 64-node study is egress simulation only; hot-document load and source fan-in cause contention. Code/artifacts promised; full cluster not available locally.

**Lab adaptation:** complement SlackTier and prior deadline-aware storage work, not replace low-bit KV or context reduction. On one CPU use explicit finite buffers, exact versioned prefix fingerprints, read-ahead, deadline aware scheduling and eviction; compare sequential fetch, eager staging, fixed-rate and deadline-aware under both short/long extensions. Independently check token/weight/config/prefix identity, no cross-session cache reuse and no orphaned descendants, interrupted pin cleanup, byte and time cost including metadata. Model-based bandwidth simulation is not measured remote throughput; measure actual cold/warm local read and recompute on Dory/Inkling where possible.

## LastKV: cross-depth recurrence and shared history

Maintainer supplied [LastKV](https://github.com/Zefan-Cai/LastKV) and
[checkpoint collection](https://huggingface.co/collections/ZefanCai/lastkv)
Dec 30. Read the [author's December release](https://zefancai.com/en/blog/lastkv/),
[MIT repository](https://github.com/Zefan-Cai/LastKV/tree/16481546c8b85acbe2e6f663ad0b69990330e0e4)
and [Apache-2.0 Qwen model card](https://huggingface.co/ZefanCai/LastKV-Qwen4-Preview/tree/d48c500c8b85e7bc4a8b2279c2d87c054223d569).
Prioritize language; video/3D results not transferred.

LastKV retains layer-local attention in the current chunk, uses a learned
blend for the preceding chunk, and retains only the final global
attention layer's KV for older chunks. Persistent storage at chunk
boundaries scales as T + (L-1)C versus LT for identical per-layer KV
dimensions. This creates cross-depth temporal feedback, unlike pure
KV eviction or quantization. Exact online-softmax merging within the
new architecture is not equivalent to the original full-KV model.
Adaptation or training required; dense attention work still quadratic,
and training activations are not compressed by the same ratio.

**Author-reported** Qwen4-35B-A3B retrofit (30 GDN layers, ten global
attention layers, donor layer 27, chunk 2048, sink 1024, rank-128 dynamic
adapter): BF16 global KV 20 to 2 KiB/token; 16-suite mean 64.9% to
62.0% (95.5% relative retention). SWE-bench-Pro 33/51 to 32/51,
OfficeQA-Pro 88.2% relative retention and LongBench-v2 83%. Blog
reports long-context H100 FP8 decode throughput 2.54x at 256K, 4.49x
at 1M (unique prompts, larger batches); single-stream latency not
improved. Model card has different reported numbers (2.25x and 6.5x
1M capacity ratio vs blog 2.54x and 6.7x), so preserve as separately
reported configurations, not independent confirmation. No wall power
or measured CPU throughput. Author says <0.1% pretraining compute,
not a low absolute adaptation budget. Mixed quality scores mask
important task-level losses.

**Actual availability check:** HF API metadata at revision
d48c500c8eb7e7bc4a8b2279c2d87c054223d569 lists 56,823,261,843
safetensor parameters (35 I64, remainder BF16), 113,646,872,640
safetensor bytes incl. 156,913,460-byte adapter; 33 full model shards.
The advertised 35B/3B active base is not the complete released file
size. No inference provider appears on model card/API. Current local
cloud computer has 9.7 GiB RAM and no NVIDIA device. Do not download
or serve the released checkpoint on this machine, or execute remote
code/vLLM patch automatically. The MIT pretraining example includes
CPU smoke configuration and 124M/760M presets; these are architecture
presets, not released trained language checkpoints. No code installed
or executed; no inference or benchmark reproduced.

**Next real-model path:** review pinned small CPU implementation and
test smoke forward/backward, causal masking, chunk boundary parity
and storage accounting against exact full-history baseline. Only
claim capability after training matched parameter/FLOP/token budgets
and independent text tests; compare local/preceding/global histories
and cross-depth ablation. Use a fixed small training budget only if
available; no paid hardware. Distinguish from ROLM (reuse approximate
attention over recurrent passes on already shared history), and the
[X560 numerical bound](../runs/X560-dev-001/README.md) whose exact
fallback erased CPU savings. Combining LastKV and ROLM is a hypothesis,
not an implementation or result. Actual checkpoint traces and hardware
are needed before claiming cache/compute improvements at model scale.
