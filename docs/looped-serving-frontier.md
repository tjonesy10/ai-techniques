# Looped and hybrid text model serving: compression versus actual capability

Primary PDF review, 2026-12-28 UTC. All numbers below are **author-reported, not our reproductions**. These are five different interventions, not interchangeable or multiplicatively composable speedups.

| Method | Mechanism | Evidence | Adoption boundary |
|---|---|---|---|
| [LoopKV v1](https://arxiv.org/abs/2611.04137v1) | Profile each (loop, layer) cell, allocate INT4, INT2 or final-loop KV pointer reuse under damage and byte budgets; read low value bits selectively | Ouro-1.4B RTX PRO 6000: 35% less stored KV than same-kernel KIVI-4, 1.7–2.2× latency-SLO goodput at maximum 16K. At matched token latency against KIVI-4 + V, only 6–8% throughput uplift; Table 1 reports Dory-4B RULER-16K 93.54 BF16 vs 94.23 LoopKV-M. | Not lossless exact answers: Ouro-1.4B last-loop-only reuse gave RULER 4.14 vs BF16 71.44, and LoopKV-M still flips individual answers (Table 4). Dory checkpoint is not established identical to our Dory2.0. |
| [LoopVQ v1](https://arxiv.org/abs/2611.05304v1) | Joint vector code across loop steps; calibrate and fine-tune codebooks rather than model weights; optionally combine TaSQ channel transform | Ouro-2.6B Table 2 general average: BF16 81.46, CQ 37.67, LoopVQ 77.69, combined 80.30 at 0.508/0.5 key/value bits; at 0.258/0.25 combined falls to 70.70. Table 3 thinking mean: 64.92 BF16 vs 63.83 combined 0.5-bit and 56.02 at 0.25-bit. | 16 × 2,048 calibration tokens, codebooks, high-precision sink and recent windows, custom SGLang kernel; 20.2 minutes calibration+tuning for 2.6B on RTX 6000 Ada. Nominal bits are not complete peak RAM. [Author code](https://github.com/mscheong01/LoopVQ). |
| [LoopExit v1](https://arxiv.org/abs/2612.17080v1) | Exit full-length prefill at midpoint, replay trailing local window, late loops reuse midpoint same-layer cache; full-depth token decoding | At 144M / 11.2B training tokens, two-seed PPL 19.625 → 19.353, five-task 50.62 → 51.03%, modeled prefill and KV reduction 48.6%; 770M PPL 12.433 → 12.259. Reported 128K TTFT speedup 1.92–1.98×. | Architecture must be trained or retrofitted (2–10% extra tokens); not a zero-training change to current checkpoints. 69B MLA cache-bank reduction differs from dense. No guarantee of exact per-case answers. |
| [2DSD v2](https://arxiv.org/abs/2612.35772v2) | Draft blocks along token and recurrent-depth axes, verify with target; optional last-loop shared KV and adapted target | H100 NVL batch-one, native caches, Table 1: Ouro-2.6B 8.44× greedy vs ordinary AR, DFlash-2 5.74×. With shared KV Table 4: 8.98× / 6.65× greedy/sampling. **Inkling 2 Mini** Table 14: native R=3, 2DSD 3.71× greedy / 3.13× sampling, official MTP 2.77× / 2.64×; R=4 4.38× / 3.82×. | DFlash-2 drafter trained; main speed results exclude repetitive capped outputs (Tables 8–9 separately include them for smaller models). Preserving the chosen target's sampling distribution does not preserve the original model if cache sharing changes it: Ouro-2.6B Hard 58.49 native → 51.36 training-free share → 57.06 after 128M-token adaptation. Dory1.0 studied, not Dory2.0. |
| [Recurrent/attention division v2](https://arxiv.org/abs/2612.01267v2) | Recurrent local shifts carry cue into key; global attention matches and copies; bilateral Ruiz scaling for recurrent state | Qwen3.5-4B/9B fixed inputs: state payload 48.0 → 12.4 MiB, macro top-1 agreement 98.78/98.80%; combined state/KV payload reduction 3.7–5.0× at 2K. Table 4 five-seed controlled hybrid 3:1 far/code recall 68.8% vs interleaved 1:1 52.5% and 7:1 64.1%. | Fixed-input agreement is not full generation utility; free-running comparisons in appendix C. Public short probes not the exact original run manifests. [Author code](https://github.com/ckpassenger/hybrid-gdn-fla). |

## Next bounded research

The actionable priority is **separate cache state identity from speculative execution**. A target model's exact output and its cache revision, token prefix, loop count, model identity and quantizer configuration must agree before accepting speculative output. Shared state should not be assumed equivalent merely because the weights are reused. A small CPU reference test can check branch rejection, rewind, prefix replay, stale cache handles, and cancellation without GPU access. This would validate runtime contracts only, not accelerate a real model.

When local checkpoints and compatible runtimes are available, use Dory2.0 and Inkling 2 Mini as already-selected backends. Compare fixed depth, exact native cache, uniform 4-bit, loop-aware allocation, and native speculative decoding before cache sharing. Measure accepted final answers per CPU-second, real RSS and setup cost across short/long text, exact arbitrary key recall, reasoning and structured tool tasks; include rejected or capped attempts. Use separately judged answer correctness and token equivalence. Do not transfer GPU rates to our CPU, multiply speedups across papers, or interpret cache bytes as complete process memory. Power measurements remain deferred.

## Implementation candidate: nano-inkling

[Source review and test plan](nano-inkling-review.md): model-specific CUDA runtime with per-visit bounded sliding KV, mapped host experts, frequency-per-byte placement, measured prefill split and verified greedy speculation. Author reports 8.9 s for 256 generated tokens from an 8k prompt on an A100 capped at 8 GB GPU memory versus 17.7 s for llama.cpp; peak host RAM still 18 GiB. Current CPU coordinator cannot run it. First compare exact reference and optimized paths with matched precision, then placement and KV/speculative variants; no paid hardware or downloads initiated.

## December 31: routed chunk reuse and guarded decisions

[ROLM author results](research-scans/2026-12-31-0000.md) address cache
read bandwidth rather than weight storage and show Dory2.0-4B 90→53 ms
decode steps at 128K on A100. This is an approximate shared-last-loop
cache method. [X560](../runs/X560-dev-001/README.md) qualifies a separate
single-head conservative error bound and exact fallback on synthetic
query trajectories. Unchecked routing changes nine of 576 decisions;
guarding recovers all but costs more row visits and fivefold CPU time.
Do not assume model-wide output equivalence or apply these CPU timings to
the authors' custom GPU implementation.
