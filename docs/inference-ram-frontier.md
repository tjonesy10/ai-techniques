# Capability versus inference RAM (Q20)

Maintainer supplied [Bleeding Edge AI Architectures](https://share.gemini.google/jAs0A3IVg01j), read December 26, 2026 UTC. Its organizing distinction between static model weights and sequence-dependent state is useful, but the generated conversation is a discovery lead, not primary evidence. Track the frontier of verified useful capability against actual complete inference memory, with other resource costs and quality boundaries held visible. This extends Q13/Q14 rather than substituting RAM for energy or economics.

## Five architectural mechanisms

| Mechanism | Candidate leads | What must be measured |
|---|---|---|
| Native low-bit training and compressed weight representations | Bonsai / PrismML, BitNet b1.58, ParetoQ, QTIP | Model file vs resident weights, scales/tables/packing, nonquantized layers and embeddings, scratch, actual kernels; separate training cost, quantization-aware training and post-training conversion |
| Hybrid recurrent/attention and compressed sequence state | Qwen3.5 Gated DeltaNet/GQA, Mamba-3, TurboQuant, MLA, NSA/MoBA/DSA, summary attention | State and KV bytes by layer and context length; recall, exact copying, reasoning, eviction, sequential vs batch serving, precision and offset handling |
| Recurrent depth and sparse experts | Loopie, Ouro, Huginn; see [looped transformers](looped-transformers.md) | Total resident parameters vs active per token, number of passes, activation and cache lifetimes, latency and exact quality at fixed RAM |
| Conditional memory and offload | Engram, StickyMoE | Host plus accelerator memory, SSD bytes, cache occupancy, transfer bandwidth and prefetch, cold misses, expert locality, working set and correctness |
| Mutable inference memory | Titans, MIRAS, TTT-E2E; see [fast-weight evidence](fast-weight-memory-evidence.md) | Base weights plus per-session mutable state/optimizer workspace, update cost, retention vs interference, exact correction, checkpoint restart, multi-session isolation |

None of the claimed speed/accuracy figures in the shared conversation are accepted as verified without original source conditions. Smaller weight files or active parameter counts need not mean smaller peak RSS. Sparse attention can reduce attention work without freeing all cached keys/values; offload can shift rather than remove RAM cost; constant-sized learned state is not exact historical retention. Stacking quantization, recurrence, sparse routing and fast weights may introduce compounded failure rather than additive savings.

## Four primary source reviews (alphaXiv selected PDF pages)

- [ParetoQ v2](https://arxiv.org/abs/2502.02631v2), Figure 7 and abstract: unified QAT comparisons over 1, 1.58, 2, 3 and 4 bits; authors observe a representation-learning transition between 2 and 3 bits. Ternary, 2-bit and 3-bit frequently improve effective model-size/accuracy tradeoff over 4-bit; CPU speed comparison favors 2-bit in their setting. This is not a guarantee for an arbitrary PTQ checkpoint, actual whole-process peak RAM or downstream exact tool tasks.
- [PRO-KV v1](https://arxiv.org/abs/2612.19709v1), abstract and Table 2: deployed cache quantizers can catastrophically degrade reasoning in some models. Authors report Qwen2.5-7B GSM8K about 80% to 0% when all layers use studied tokenwise cache formats; prompt-conditioned pre-RoPE mean removal restores much lost quality without training. Their vLLM implementation of TurboQuant differs from original TurboQuant (no QJL). Extra storage is one FP16 vector per KV head/layer per request; the reported Llama-3.1-8B example costs 64 KiB. This is a high-priority counterexample to claims of nearly lossless cache compression. No local replication yet.
- [Native Dual Pools or Shared Paging? v2](https://arxiv.org/abs/2610.15755v2), abstract and §1: tested four modified vLLM memory organizations for recurrent/convolution/attention states. Native dual pools versus refined shared paging depends on memory, concurrency and admission headroom; checkpoint lifetime influences reuse. Fresh-seed retention interaction's reported confidence interval includes zero, and retained-state continuation correctness remains unresolved.
- [The Effect of Layer Ordering in Hybrid Architectures v1](https://arxiv.org/abs/2610.18104v1), §3.1 and Figure 2: two-layer Transformer/Mamba ordering strongly changes segmented retrieval and exact-copy performance on small synthetic tasks at fixed *proxy* inference memory, averaged five seeds. A task-specific ordering can achieve near-perfect performance while competing orderings plateau far lower; not actual peak-RAM measurements or general language performance.

Additional leads surfaced via alphaXiv: [Mamba-3 GPU core](https://arxiv.org/abs/2611.20409), [oscillatory dynamics](https://arxiv.org/abs/2610.13341), [Rethinking Mamba-3 integration](https://arxiv.org/abs/2611.39862), [Modular TTT](https://arxiv.org/abs/2608.07110), [ParaTTT](https://arxiv.org/abs/2610.38255), [Select-TTT](https://arxiv.org/abs/2610.36794), [TTT error correction](https://arxiv.org/abs/2610.16268), [Systematic Analysis of Hybrid Linear Attention](https://arxiv.org/abs/2507.06457), [Complementary Memory Systems](https://arxiv.org/abs/2506.00744). Named methods in table remain leads until original paper/model card, exact version, license and relevant benchmarks are checked.

## Accounting and proving grounds

Report a Pareto set, not a single capability/GB ratio that rewards low coverage. Use independently accepted whole-task outcomes and fixed quality/coverage floors. Count cold loader peak, warm resident weight/workspace, KV/session state, allocator/runtime overhead, all simultaneously active workers, host and accelerator boundaries, external cache/tools and disk separately. Avoid double-counting shared/unified memory or treating mapped bytes as resident bytes. Report incremental bytes per additional sequence token and concurrent session, measured peak RSS/device allocation and task latency at 1/4/16 sessions where feasible. Report actual loaded model and precision—not theoretical size only. Include degradation by task, including invalid-but-well-formed output.

1. **Matched local checkpoint quantization:** extend [X79](../runs/X79-heldout-001/README.md) from perplexity to exact language tasks at pinned same-model GGUF file/RAM/latency. Test context-length sensitivity, not just short bench. Record unsupported native low-bit kernels honestly; no from-scratch training or large downloads until justified.
2. **KV versus recurrence:** compare FP/base KV with quantized KV and bounded replay/state under matched prompts, actual cache backend and context, then exact evidence/semantic decision accuracy with long and short contexts. Use PRO-KV-style offset only with independently validated implementation; do not conflate original TurboQuant with a runtime preset.
3. **Layer ordering and recurrent depth:** repeat bounded context recall, copy, revision demands at equal total-state budgets, inspect actual small checkpoints or isolated arithmetic; account for longer inference latency. Avoid claiming a new backbone by only simulating memory byte formulas.
4. **Conditional memory and offload:** verify deterministic exact lookup vs routed cache under trace replay before running an offloaded checkpoint, count transfer traffic, miss penalties, total host+device working set and correct outcomes.
5. **Composition:** independently compare each mechanism, then combined arm; measure if whole system outperforms a simpler small specialist+exact tool and whether each contribution survives adversarial stale/evidence/copy cases. Keep perfect retention external even if a compact learned cache helps.

The current X79/ARLoop/fast-weight results are groundwork, not validation of these five frontier claims. Power measurement remains deferred. The user-provided shared overview and paper leads are not a license to install arbitrary code or spend money.

## Follow-on source comparisons

- [Sub-4-bit weight frontier](sub-four-bit-weight-frontier.md): Bonsai, BitNet and ParetoQ are distinct deployment/training routes, not interchangeable nominal bit widths.
- [Conditional memory and KV compression](conditional-memory-and-kv-compression.md): Engram and TurboQuant have complementary resource targets; test interaction, shifted costs and real exact correctness.

- [Fast QJL](fast-qjl.md): structured residual/key sketches; test estimator bias, variance and downstream softmax before fused-kernel claims.

- [Per-layer memory](per-layer-memory.md): N-gram PLE versus Engram, unimodal learned lookup and external evidence; source-checked serving proxy limitations.

- [Shared table and deadline placement](shared-table-deadline-placement.md): Chorus versus per-layer PLE, plus SlackTier runtime scheduling.

### Serving precision is part of the model's behavior

[X198](../runs/X198-heldout-001/README.md), [X202](../runs/X202-heldout-001/README.md), and [X204](../runs/X204-heldout-001/README.md) demonstrate a previously documented dynamic-quantization issue on a small actual NLI deployment. ONNX Runtime maintainers [explained batch-dependent dynamic quantization in issue #10111](https://github.com/microsoft/onnxruntime/issues/10111) in January 2022: activation scales and zero points can vary with the batch. The [official quantization guide](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html#method-selection) distinguishes dynamic values from fixed calibration-derived constants. These are established mechanisms, not a novel discovery by this lab. X204's same-publisher FP32 control was bit-exact under fixed-peer substitution and padding; QUINT8 changed 3/24 decisions at fixed shape. Neither export is inherently a factual authority. X205 tests full-census FP32 scheduling; test static QDQ and weight-only quantization separately with a source-disjoint calibration set and matched profiles, including failed quality/latency gates. Per-input reproducibility must be assessed with varying peers and batch shapes, not only repeats of one batch.

- [KV-cache research resources](kv-cache-research-resources.md): literature discovery, layer budgets, batched working-set reuse, looped shared latent state, non-prefix reuse, and shared-context correctness; KVCache-Factory and LMCache as distinct validation platforms.

- [Elastic latent recurrence](elastic-latent-recurrence.md): separate fixed weights, additional layer execution, approximate last-loop attention state and measured task completion. The released Dory2.0-4B checkpoint is an implementation lead, not a local benchmark.

- [Muse Glimmer 1.5](muse-glimmer-resource-review.md): local/global attention, different KV precisions and a separate speculative drafter; estimated payload accounting is not measured memory.

- [GLM-5.4 looped MoE](glm-54-loop-transformer.md): dual-bank KV with bounded second-pass window, sparse-index reuse, and large-model deployment resource accounting.

### [The 2KB Token: Attending Directly to a Shared Cross-Layer KV Cache](https://arxiv.org/abs/2612.40502v1) (2026-12-24)

Author-reported only (§§2–4, Tables 1–8). Qwen3-4B LongBench 56.92 vs 57.31 exact; 84.7 MB vs 4.72 GB KV at 32k; single decode 20.2 vs 18.6 tok/s; 64 concurrent 32k sequences vs 3 exact. Llama 58.39 vs 59.08 LongBench. Cyclic shard saves traffic; folding is mathematically exact for reconstructed codes, not exact original KV.

Mechanism: Shared cross-layer int4 KV code with cyclic layer-local shards and folded attention. 6.4 h Qwen4B and 3.9 h Llama8B training on L4; 453.8 MB Qwen4B codec, pays back after ~3100 tokens.

Limits: Author results only, GQA models and one L4; 2KB excludes fixed buffer and codec. Free-running Qwen0.6B perfect copy 64% vs exact 80%, new-span recall 45% vs 95%. Quality degrades at 1–2 bits; no CPU or production long-horizon proof.

Lab implication: Long-context workloads where codec storage and training cost amortize. Implementation lead: https://github.com/hashgrid-labs/kvbits

### [SUBCUBIC-LLM](https://arxiv.org/abs/2612.40290v1) (2026-12-24)

Strassen-Winograd replaces eight block products with seven; additional sums are recomputed in higher precision or cached for static weights. CUDA fuses epilogues and overlaps communication, reclaims weight-sum buffers for KV cache, and chooses conventional multiplication below 128 token rows. Author Tables 4–7 report up to 28% lower P90 disaggregated-prefill TTFT, 10% lower decode TBT and 12% lower LoRA step time on H200, with benchmark differences spanning −1.47 to +2.33 points (not bit-exact). The batch-128, 27B–816B GPU setup and fused implementation do not demonstrate batch-one CPU benefits; cache and transfer costs matter. A CPU experiment can compare native BLAS to a single-level precomputed-weight variant over rectangular projections, verifying precision and timing both preparation and reuse, without claiming reproduction of the CUDA system.

See [Open-Neon architecture review](open-neon-review.md) for a Gemma-inspired research prototype combining sparse experts, hybrid attention, attention residuals and an MTP drafter. The reference implementation retains full local KV history and does not verify drafted tokens, so its advertised architecture is not evidence of serving efficiency or replication of Gemini Neon.
