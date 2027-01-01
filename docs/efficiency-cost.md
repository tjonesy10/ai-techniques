# Efficiency and cost-effectiveness

Maintainer priority added 2026-12-24 CT. Q13 and Q14 are core objectives,
alongside the 20 W long-range energy target. Wall-power measurement remains
deferred; cost and computational efficiency work continues independently.

## Questions

1. Can a system avoid unnecessary computation rather than execute cheaply
   (reuse verified results, exact routines, cache hit validation, selective
   routing, adaptive depth, staged search, sparse retrieval, abstention)?
2. At equal independent acceptance and safety, what is the Pareto frontier
   of CPU/GPU time, latency, peak memory, storage, context and training data?
3. What are the breakpoint workloads at which a sparse specialist, small
   pretrained model, larger fallback, multi-agent team, diffusion, looped
   model or hybrid becomes cost-effective? What changes with concurrency,
   context length, batch size, correction rate, cache reuse and task horizon?
4. Can training, distillation, skill acquisition and continual adaptation
   pay back their upfront cost without degrading old behavior?
5. What hidden overhead comes from model initialization, orchestration,
   messages, repeated context, validation, failed attempts, cloud idle,
   maintenance and human review? Do the savings survive shifts in workload?
6. How can an AI allocate limited time, tokens, memory and money, including
   when to stop or escalate, without gaming acceptance or moving costs?

## Comparable accounting contract

Per task record: attempted, accepted by independent evaluator, failed,
abstained, timed out, escalated, wrong accepted; input/output tokens and
model/tool calls by component, cumulative compute time and wall elapsed
(where actually measured), peak RSS / memory boundary, bytes moved/stored,
retry and verification costs, human review minutes, direct USD billed if
known. Record runtime, concurrency, hardware and quality floor. Report
cold initialization and steady-state separately. Avoid adding concurrent
wall times as if serial; CPU-seconds and elapsed time differ.

For workload totals, denominator is independently accepted outcomes,
not generated tokens, predicted actions or attempts. When accepted count
is zero, any resource-per-accepted ratio is **undefined**. Include all
costs of failed, retried and abstained tasks in numerator. Keep coverage,
quality, latency and safety metrics visible so low coverage cannot win
by answering only the easiest cases. Compare matched workloads, safety
and acceptance floors before ranking. Pareto dominance needs at least
one improvement and no worsening on the specified axes; unknown axes
prevent a full dominance claim.

Separate accounting:
- Direct measured cash: actual bills, attributable paid calls, fees.
- Operational resources: measured CPU/GPU seconds, elapsed, memory,
  storage, request volume; no inference of watts from proxies.
- Setup/learning: asset preparation, training, adapter learning, tuning,
  human setup, evaluation and maintenance (separate one-time vs recurring).
- Scenario-only monetary model: explicit date/currency and published
  price, utilization, depreciation horizon, workload, labor assumption.
  Report marginal and fully loaded cost separately, include sensitivity.
  Do not claim zero total cost just because local inference has no API bill.
- Energy: only measured wall-input after X01 resumed; otherwise unknown.

Illustrative break-even (not a measured result): if specialist setup
costs S dollars and per-accepted-task total cost decreases from A to B
with equal quality, break-even count is S/(A-B) when A>B. If quality and
coverage differ, equalize the delivered workload and count fallback,
review and rejection costs first. No break-even when savings are not positive.

## First executable work

1. Apply the contract to historical runs X18–X41 without fabricating
   unavailable timing or dollars; produce a comparable subset and missing
   metrics inventory.
2. Measure cold and warm ARLoop/PreNormLoop matched checkpoint CPU readiness,
   then frozen quality/effort comparison; include same prompt, token count,
   loop depth, cache policy, latency/RSS, accepted results and failed calls.
3. Compare modular route policies against cheapest exact/specialist baseline
   and fixed large model, including wrong routing, retry and verification.
4. For teams, compare single/flat/hierarchical/nested/competing groups on
   equal end-to-end task budget, with all inter-team messages and coordination
   costs, not only the successful worker.
5. Build a constraint-aware budget controller and independent audit. Test
   fixed effort vs adaptive stop/delegate/ask on new workloads. No paid
   resources or new external services without authorization.

## Explicit inference memory frontier

See [Q20](inference-ram-frontier.md) for the five architecture pillars and whole-system memory metrics. Compare task-specific Pareto sets at matched coverage, context and concurrency rather than parameter count or advertised bit width.

## PanPipe: training schedule for heterogeneous attention

[Primary paper](https://arxiv.org/abs/2612.40826v1) · [Implementation](https://github.com/baidu-baige/LoongForge). Author benchmark: three architectures, 3B/15B/30B sizes and 64K–1M sequence lengths on 8/16/32 A800 80GB GPUs, BF16 and activation recomputation. Cost basis uses query count, full causal pairs and top-K pairs with separate operator throughput coefficients for each stage and pass. Minimize the worst stage's forward-peak plus backward-peak slot bound rather than one chunk's summed cost. Wins vs Megatron 23/24 runnable, 18 additional feasible; max 1.45× throughput and 2.15× lower peak memory. Against uniform, 35/42 wins including all 24 long settings. Short settings sometimes lose and uniform can use less memory; all 3B variants OOM at 1M. First reproduce partition objective on CPU with exhaustive small cases and independent schedule verification, then compare measured end-to-end cost if hardware becomes available. No inference or power claims.

## Randomized schedules for smooth convex optimization

[Grimmer, Shu and Wang, arXiv:2612.42935v1](https://arxiv.org/abs/2612.42935) prove two strictly improved expected worst-case bounds under exact first-order oracles for L-smooth convex objectives. A single coin flip selects between two predetermined first-order algorithms and reduces the asymptotic normalized final squared-gradient constant from 2 to 1.988 (Theorem 1.1). A recursive paired random stepsize schedule at N = 3^m − 1 improves the exponent from log2(1+sqrt(2)) = 1.2715533 to log3(118/29) = 1.2774195 (Theorem 1.2). Recomputed logarithms agree with the paper. The theoretical exponent advantage alone is modest (factor 1.084 at N = 10^6, ignoring differing constants and admissible horizons). The authors mention a more complex AI-assisted search reaching at least 1.32, not the explicit theorem established here. Optimal momentum methods can achieve N^-2 objective-gap rates, and their cited lower bound for span methods resists randomization. This is not a result about nonconvex neural training or stochastic gradients.

A bounded follow-on could evaluate the exact randomized schedule for small convex residual heads or continuous calibration subproblems, with known curvature bounds and fixed seeds. Compare plain GD, silver schedule at its admissible lengths, appropriately tuned accelerated/closed-form solvers, and deterministic/adaptive strategies at matched exact gradient evaluations and total CPU. Record tail losses and spikes as well as means; do not extrapolate to GRPO, LoRA or arbitrary nonconvex learning. No code or theorem verification beyond reading and numerical arithmetic in this review.

## Ternary language models: native training, conversion, and verified execution (2027-01-01 UTC)

User-requested explicit text-first research track. Ternary weights have three symbols, -1/0/+1, multiplied by a learned scale. The nominal log2(3) bits is not total resident bytes; account for group padding, scales, embeddings/head, cache, activations and runtime overhead. Ternary storage is not symbolic learning: native QAT still trains high-precision master parameters with gradients. An integer dot product can be exact even when the surrounding model is approximate.

### Moonshot source review

[Moonshot at 5907eed](https://github.com/ParthB21/moonshot/tree/5907eed97907cd316fc8670ab44bbb1a6500fc60) (MIT) rebuilds BitNet b1.58 2B inference in NumPy before CUDA optimization. Its [bandwidth model](https://github.com/ParthB21/moonshot/blob/5907eed97907cd316fc8670ab44bbb1a6500fc60/setup/SPEED_OF_LIGHT.md) uses measured 249.5 GB/s on an RTX 4060 Laptop GPU and a 1.217 GB per-token traffic estimate at context 512: 521 MB ternary weights, 657 MB output head, 39 MB KV. Recomputed idealized ceiling 205.01 tok/s; changing only packing to five trits/byte gives 224.21 tok/s, not a measured generation rate. The full-precision vocabulary head accounts for 54.0% of modeled traffic. Context growth, dequantization, memory transactions, activation traffic, compute, launch and shared-resource contention can lower realized throughput; bandwidth assumption is workload-specific.

The [README](https://github.com/ParthB21/moonshot/blob/5907eed97907cd316fc8670ab44bbb1a6500fc60/README.md) reports 5/5 matching first generated tokens and 4/5 matching 16-token greedy continuations; the fifth passes a near-tie rule. [Generation test](https://github.com/ParthB21/moonshot/blob/5907eed97907cd316fc8670ab44bbb1a6500fc60/tests/test_generate.py) stops comparing after the first differing token within a 0.5 logit gap, so this is not full trajectory equivalence. The reported 12% final activation error threshold was relaxed from 3%; the ground-truth generator's Transformers version 5.20.2 differs from requirements <5. [Packed decoder](https://github.com/ParthB21/moonshot/blob/5907eed97907cd316fc8670ab44bbb1a6500fc60/components/bitlinear.py) subtracts one from a two-bit code, so the reserved code 3 becomes +2 rather than a rejected trit; this is a malformed-input concern, not a demonstrated valid-checkpoint error. Reference accumulation uses int64 and explicit add/subtract or integer matmul. No upstream code executed or benchmark reproduced.

### Primary-source map and evidence limits

| Direction | Representative source | Evidence and decision |
|---|---|---|
| Native ternary QAT | [BitNet b1.58 2B4T](https://arxiv.org/html/2504.12285v1), [model weights](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T) | 4T pretraining tokens; separate BF16 master and packed inference artifact. Table 2 non-embedding footprint 0.4 GB vs Qwen2.5-1.5B int4 0.7 GB; 53.17 MMLU vs 58.06 GPTQ, 58.38 GSM8K vs 50.57. These are differently trained instruction models, not a matched quantization ablation or whole-process RAM. |
| QAT allocation | [ParetoQ](https://arxiv.org/html/2502.02631v2) | ~90% full-precision/10% QAT optimum in a 125M/100B-token sweep; no universal recipe. The authors find ternary/2/3-bit competitive per model byte, but small GPU shapes can favor 4-bit due to conversion overhead. |
| Conversion | [CAT-Q](https://arxiv.org/abs/2606.26650), [RoleQ](https://arxiv.org/abs/2610.21808) | Calibration-based ternarization and functional-axis scaling respectively. CAT-Q's 512 calibration examples leverage paid-for pretrained weights; not a reduction in original pretraining. RoleQ claims 1.59 bpw and improvements using role-sensitive scales and an optional sparse second plane; whole-runtime parity remains to test. |
| Whole-model ternary | [Ternary Bonsai 2 family](https://prismml.com/news/bonsai-2-family), [Bonsai 2.5](https://prismml.com/news/bonsai-2-5-27b) | Publisher reports 0.43/0.95/2 GB language model footprints at 2/4/9B; applies ternary to head and embeddings too. 27B variant ~5.9 GB; evaluate text only, with comparable task success. Actual device memory incl. KV, runtime and weights can be higher. |
| Practical inference | [bitnet.cpp](https://arxiv.org/abs/2502.11880), [Microsoft implementation](https://github.com/microsoft/BitNet) | Lossless ternary lookup/table and 2-bit representations; reported maxima 6.25x over full precision and 2.32x over other low-bit baselines. No universal speedup; use as CPU comparator rather than rewrite it. |
| Distribution-aware packing | [BITCOS](https://arxiv.org/html/2609.16338v1) | Presence bitmap + compact signs costs 2-z bits per trit before metadata. With block-aligned five-trit packing 1.625 bpw, threshold z>37.5%; 26/29 observed models benefit. BitNet zero density 42.19%, ~1.5781 symbol bpw; CAT-Q Qwen3-1.7B achieves 1.485. Max reported end-to-end decode gain 1.18x CPU / 1.27x GPU, not a generic 1.28x full-model win. |
| Activations/cache | [BitNet a4.8](https://arxiv.org/abs/2411.04965) | Mixed 4/8-bit activations and intermediate sparsity plus 3-bit KV support; explicitly separate weight, activation and cache quality and speed effects. |
| Negative control | [Qwen3-4B post-training ternarization](https://arxiv.org/abs/2609.01962) | Reported capability mean 64.5→54.7%; 3.96 GiB packed artifact lacks full generation test; one Triton shape 4.6x slower than FP16 cuBLAS. Compression does not imply speed or capability. |

### Proposed experimental sequence (not yet preregistered or run)

1. **Verified packed dot product:** compare ordinary integer reference, 2-bit, block-aligned five-trit and presence/sign encodings at matched shape and exact weights. Reject unused codes, invalid tail bits, scales, padding/shape mismatches, wrong row strides and signed-activation extremes. For activation range [-128,127], unsigned dimension K, bound |dot|<=128K; int32 sufficient for K<=16,777,215 under exact input assumptions. Include malformed +2, block boundary, all-zero and mixed-sign controls. Prove decoder bijection and dot equality with Lean or Verus; prove no unchecked integer overflow. Benchmark actual encoded bytes and CPU time at real-ish shapes under fixed seeds, report zero density and overhead; optimized bitnet.cpp remains the baseline.
2. **Frozen real-native model comparison:** start BitNet 2B4T GGUF, version-pin tokenizer/backend and verify file digests/license, compare released reference with bitnet.cpp at fixed prompts, batch/context/threads and matched precision. Then introduce Bonsai 2 2B/4B as separately trained and packed system-level alternatives, plus same-base full/4-bit comparators when available. Report prompt, head, decode and peak resident memory separately; answer correctness and abstention under our frozen task contracts, tokens/s, accepted outcomes per CPU-second. Do not label near-ties exact or use a single model as judge.
3. **Integration:** use cheap ternary proposer/router with exact symbolic execution, revision-bound memory and independent verifier. Compare against direct ordinary code and small dense baseline, no assumed advantage from ternary, model size or loop depth. If compute is budgeted later, experiment with ternary recurrent cells and discrete weight edits on small exact tasks; compare direct compilation, learned QAT and symbolic search at fixed data and total compute. Architecture change is separate from quantization and needs fresh baselines. Do not start full pretraining or paid hardware; no power measurement in this phase.

### Preemptive Prompter: small decision model for speculative preparation

[Model card](https://huggingface.co/ecogpt/preemptive-prompter/blob/8b9858a0bf0758ad251181f411c58b573affc66a/README.md), [replay results](https://huggingface.co/ecogpt/preemptive-prompter/blob/8b9858a0bf0758ad251181f411c58b573affc66a/source/training/replay/results.md), [license](https://huggingface.co/ecogpt/preemptive-prompter/blob/8b9858a0bf0758ad251181f411c58b573affc66a/LICENSE). Noncommercial code and weights (including derivatives); commercial use needs permission. Source review only; no copied weights, code, user drafts or model execution.

A 1.107M-parameter recurrent character/event model (~2.95 MB JSON, int16 stored weights with scales) scores readiness as a user types, combining a 512-unit text encoder, 56-unit event encoder and timing/context features. It can reuse predicted-character state; scores are not calibrated send probabilities. Typed v2 changes the final typed-score layer. On the author's 2,880-session simulated multilingual replay (2,400 sends), at 0.20: useful starts 1,251→1,288, discarded 1,592→1,425, mean lead 224.65→224.10 ms; 52.5% of starts still wasted. On 128 long prompts v2 wastes 9.13 starts/send at that threshold; with a two-start cap it gets zero useful starts. In 1,000 English OpenAssistant replays, punctuation alone catches 618 sends with 107 discards; v2 at 0.50 catches 630 with 176 discards. Timing simulations measure preparation opportunity, not realized inference latency savings. Private live abandoned-draft rates and workload cancellation costs remain unknown.

**Lab direction:** Generalize from typing prediction to cheap, uncertainty-aware decision policies for proactive preparation. Separate reversible local preparation (preload weights, preallocate cache, compute reusable prefix state, plan candidate steps with synthetic inputs) from any externally visible or irreversible action. Bind provisional artifacts to account/session, full intent/content revision, attachment digests, evidence/policy/permission revision and work budget. Invalidate on edits, abandonment, session switch, permission revocation or changed dependencies; require current explicit intent and validated authority before publication or effect. Do not transfer or log drafts, pointer or typing traces by default. Compare no speculation, idle timer, punctuation/transition rules, calibrated compact policy and budget-aware reusable-prefix-only policy using independently generated, held-out simulated edit sessions and action costs. Include abandoned, long, corrected, multilingual and simultaneous-send inputs; measure actual CPU, queue contention, cancellation lag, first-visible-result latency, accepted-work savings, waste and all false publications. A correct early guess is not approval. Reuse existing durable effect fencing, and prefer cheap rules if the learned policy cannot improve the joint latency-cost frontier; study a clean-room implementation rather than incorporating restricted software into a commercial system.

### PHOTON: hierarchical autoregression and recursive latent updates

[Ichikawa et al., arXiv:2512.20687v2](https://arxiv.org/html/2512.20687v2), Tables 1–3, Appendix A/B. Source review only. Bottom-up aggregation into progressively shorter causal latent streams; top-down chunk-local decoders perform bounded attention. With 4×4 chunking, RecGen retains the top-level global cache and advances it every 16 tokens using decoder-derived bottleneck summaries. Training adds optional reconstruction consistency. Exact equivalence to re-encoding is conditional on identical bottleneck states and deterministic updates; small cosine error is not sufficient.

H200, roughly matched 600M–1.2B sizes/training FLOPs, 2,048-token training context. At 600M decode-heavy (128 input/2,048 output), vanilla vs HierGen vs RecGen: 0.230/0.023/0.012 GiB per-sample KV, 1.69/70.43/163.71k tok/s. Reported 1,856× throughput-per-KV-GiB for RecGen vs vanilla is **not** single-request speed or total memory improvement. HierGen PPL 29.91 vs vanilla 22.38; finer 2×2 chunks 24.28 PPL and 52.01% mean zero-shot accuracy vs 48.72% for 4×4. Appendix B.3 explicitly leaves RecGen likelihood/zero-shot evaluation unresolved; reported quality uses teacher-forced HierGen. RecGen quality at long rollout horizons therefore unestablished. Not a drop-in cache transformation of existing models.

**Lab test:** investigate multi-rate computation as a complement to looped reasoning and exact symbolic memory. Compare fixed-window flat and two-level causal models at matched parameter/training budgets, then compare exact re-encoding, reconstructed coarse updates and periodic independently audited refreshes. Begin with small generated sequences with exact entity binding and delayed state-dependent queries; test unseen length/composition, chunk-boundary perturbations and late corrections. Explicitly distinguish teacher-forced results from actual free-running generation; measure prediction distributions, binding correctness, stale/missed facts, cumulative error by rollout distance and refresh cost. Benchmark single-stream latency and multi-stream throughput separately, total resident weights/cache/allocator memory, CPU-seconds per accepted answer, and training cost. Use an exact symbolic event-state revision baseline; test whether coarse neural representations save work without losing facts, not whether compression alone is impressive. No training or hardware run in this review.

### Population refinement after annealing: I-PRP

[Ichikawa, arXiv:2611.33766v1](https://arxiv.org/html/2611.33766v1), §§3–4, Appendix D. Training-free refinement of saved discrete candidates: locally optimize the top K, traverse coordinate differences between the best optimized candidate and others (allowing uphill moves), locally optimize copies of intermediate states, and reinsert strict improvements. Exact finite-state descent retains the baseline and terminates; the final certificate covers only explored paths, not global optimality or general constraint feasibility.

Author-reported identical-population results: 29 improvements/61 ties across 90 pairs; G-set 15/15 wins, +194.6 cuts. GH200 median extra refinement 62.6s versus 1.48s annealing; runtime-matched longer annealing/restarts nevertheless lose all 15 G-set pairs. RBtest improvement over longer annealing is inconclusive. Six ER archives: K=8 achieves +20.667 vs K=64 +25 cuts, costing 1.946 vs 25.491s. Stronger-than-one-flip diagnostics are empirical only. No local replication.

**Lab direction:** Reuse independently generated discrete candidate populations for program synthesis, ternary weight edits, and graph search rather than discarding all but the current best. First verify an integer objective on fresh small graphs, exact exhaustive optima where feasible and independent objective/constraint checks. Compare best-of-population, all-endpoint polish, budget-matched restarts, random perturbations, one relinking pass, and iterative relinking with identical initial archives and matched total CPU. Report distinct basins, accepted improvements, time/quality Pareto front, stagnation and replay determinism. For typed program/weight candidates, restrict relinking to compatible interfaces and retain last accepted program; never promote merely because a penalty or proxy score improved. Verify exact invariants and reserved task results separately. Consider the same approach for Ramsey search only after independent triangle/independence verification; a near-miss is not a witness. No claim of global search completeness, polynomial complexity, or cross-domain performance.


### Quantized learning dynamics and sign persistence

- [High-Dimensional Learning Dynamics of Quantized Models with Straight-Through Estimator](https://arxiv.org/html/2510.10693v1), Ichikawa et al.: one-pass online SGD for high-dimensional Gaussian linear regression, not transformer training; quantized weights and inputs, identity surrogate gradient, squared loss and ridge. Under the paper's assumptions, microscopic stochastic and macroscopic deterministic limits explain learning plateaus, saturation, and sensitivity to quantizer range. The experiments vary 2–5-bit settings, range and input precision (five seeds); narrower ranges or coarser inputs can slow convergence and raise the error floor. Its symmetric 2-bit convention comprises three levels. Test actual discrete transitions, scale and activation precision together; no extrapolation of linear-regression convergence guarantees to LLMs.
- [Sign Lock-In](https://arxiv.org/html/2602.17063v2), Sakai and Ichikawa: sign changes become rare under specified bounded-update/re-entry conditions. In a sampled Pythia-1B histogram, 168,032/200,000 entries had zero effective sign flips; this is not a census of raw weight signs. A regenerable low-rank sign template plus magnitude compression is trained from initialization. Reported sub-bit accounting covers selected linear tensors, not full-model resident memory; small text/classification experiments do not establish frontier reasoning or decode speed. A reproducible random seed alone is not the same as a computationally useful low-rank carrier.

**Lab direction:** First reproduce Gaussian regression at fixed sample/operation budgets, crossing quantizer range, activation bits and step size; compare STE with direct discrete search and exact held-out loss. Then compare free signs, seeded fixed random signs and structured reproducible signs in a small text network. Account for scales, exceptions, untouched tensors, training state, padding and regeneration compute. Compare matching actual storage and held-out quality; neither paper establishes faster whole-model inference or proof of semantics.

### Fujitsu Kozuchi Agent: verification over candidate populations

[Paper v1](https://arxiv.org/html/2608.15579v1), sections 4, 7–9; [public artifacts](https://github.com/marscod/kozuchi-agent-artifact), [agent code](https://github.com/FujitsuResearch/kozuchi-mini-swe-agent). Qwen3.5-27B without tuning uses explicit repair phases, a single logical action interface, durable handoffs and independently generated cross-candidate tests. Official result 374/500 Python SWE-bench Verified and 41/128 Multi-SWE-bench Java. Internal Python comparison: mean single run 338.6/500, eight-candidate ordering 362, own-tests-only estimated 346, cross-test selector 376, oracle 408. The cost is substantial: eight generations, 21,635 patch-suite executions, and median 490 calls/6.20M prompt tokens per archived trajectory. GPU-hour accounting is estimated, not measured. 115/126 unresolved Python instances were semantically wrong fixes; clean application is not correctness. Phase/persistence/tool components are not independently ablated.

**Lab direction:** Replay archived candidate/suite outcomes if licensing and isolation qualify; freeze hidden outcomes and compare single candidate, fixed K, own tests, cross tests, budgeted adaptive K and counterexample-guided repair. Include independent tests and deliberate weak/biased test suites; record accepted fixes, incorrect promotions, selector regret and total execution cost. Protect evaluator identity and revision, reject stale artifacts, and avoid untrusted code execution outside sandbox. No external benchmark score claim without independent grading.

### 2026-12-31 collection: compression, decision specialists and governed adaptation

All 14 user-shared identifiers and abstracts resolved on arXiv; entries below are abstract-triaged unless stated otherwise. These are research leads, not replications or implementation commitments.

| Paper | Mechanism / relevance | Minimum next comparison |
|---|---|---|
| [LPCD](https://arxiv.org/abs/2512.01546) | Relax a submodule-wide reconstruction objective, project back to layer-wise quantizers. | Same checkpoint/format/calibration budget: layerwise vs submodule. |
| [OneComp](https://arxiv.org/abs/2603.28845) | Resource-aware staged PTQ from deployable pivot through refinement. | Pin code/licensing; compare layout, quality and full runtime cost at each stage. |
| [Signs Beat Floats](https://arxiv.org/abs/2605.24058) | LoRDBA binary factors with channel scales for swappable adapters; reported >10x adapter footprint reduction at r=16, up to 8% prefill overhead and ~1.6x training memory vs fp16 LoRA. | Match actual adapter bytes and quality; compare base-only, LoRA, binary and symbolic skill. |
| [Decision Model Factory](https://arxiv.org/html/2610.34956v1) | Direct allowed-option logits, calibrated LoRA and optional distillation, shared evidence prefill. Table 1 E4B DF-Small 31.97→52.96 Japanese Task Avg; five variants improved. | Source-disjoint calibration, label permutation, abstention, export parity; compare ordinary classifier and typed rules, then full cost. |
| [LOGOS](https://arxiv.org/html/2607.10878v1) | Versioned packs, normalized traces, governed promotion; root policy and evaluator remain outside ordinary evolution (§2–3). | Mutation tests for evaluator drift, permission escalation, stale approval, and idempotency. A passing gate is not authorization; rollback of configuration is not undoing external effects. |
| [EVE-Agent](https://arxiv.org/html/2605.22905v1) | Evidence span rewarded by marginal answer improvement. Table 2 seven-QA mean EM 0.115→0.221 vs matched Dr. Zero; evidence judged by GPT-4.1, not proof. | Add source/revision/span identity, independent entailment and counterfactual decoys; distinguish useful evidence from answer leakage. Training used 8 B200 GPUs; start with offline evaluation. |
| [ARC](https://arxiv.org/abs/2607.25066) | Append-only addressable observations and compact references; reported NIAH 88.12→99.40%, LongBench-v2 Hard 28.25→29.97%; serving estimate not measured. | Compare exact address recall, similarity search and summary on revision changes, permissions, aliases and mixed long-horizon tasks. |
| [CASA](https://arxiv.org/abs/2609.25916) | Kronecker-factored activation sensitivity and cross-layer precision allocation; scalar surrogate distortion can depend strongly on conditioning. | Fixed actual byte budget, held-out loss, alternative bit allocation and end-to-end kernel support. |
| [JointQ](https://arxiv.org/abs/2611.20384) | Discrete single-code changes and joint continuous scale refit; 14/16 mean zero-shot gains, 12/16 perplexity improvements; regularization contributes to largest gains. | Compare GPTQ, refit-only, integer-only, joint, regularized at identical budget. Calibration monotonicity does not imply held-out improvement. |
| [ICBQ](https://arxiv.org/abs/2608.09595) | Revisit pairs at chunk boundaries to mitigate cross-block quantization error; conditional contraction bound. | Match calibration examples and compute; compare extra polish elsewhere vs seam revisit. Especially relevant for looped/shared weights. |
| [MDBF](https://arxiv.org/abs/2512.24545) | Shared binary bases with richer magnitude envelopes. | Match total bytes including envelope scales, rank and packing; compare effective matrix reconstruction and measured CPU throughput. |
| [QRAQ](https://arxiv.org/abs/2608.05240) | Context-dependent incompatible sign readouts under fresh-copy logical quantum assumptions; theoretical and simulated. | Defer quantum path; test classical context-specific sign banks at equal storage, then account for readout/shot cost if physical hardware becomes relevant. |
| [Thermal Min-Max Games](https://arxiv.org/abs/2602.14858) | Temperature-controlled bounded rationality in random game ensembles. | Compare finite exact game equilibrium with temperature-based approximate routing; reject extrapolation from ensemble averages to agent governance. |
| [Verify–Repair–Reselect](https://arxiv.org/html/2609.19515v1) | Retain winner, repair top two and generate new approach when uncertain. Wins/ties/losses 9/4/3 across 16 settings; LiveCodeBench all-wrong-pool recoveries 18/117 Gemma and 7/215 Qwen; reselection also discards correct candidates (§4). | Equal total compute: independent extra samples vs targeted repair vs retained winner with exact verifier; measure recovery, regressions and cost. |

**Integration priority:** A small option-only specialist should propose actions to the existing typed execution/verification runtime, retrieving exact revision-bound evidence on demand. A verifier should return counterexamples, not merely a rank; reserve the previous approved artifact while attempting repairs. A proposal that improves a proxy is never enough to promote a new model, skill or policy. Compare decision model with direct code, explicit ambiguity/abstention, and calibrated classifier before an expensive neural training run. This connects Decision Model Factory, ARC, LOGOS, EVE, Kozuchi and VRR to the current prototype rather than adding six new frameworks. Parallel compression work should begin with native ternary and sign/scale operations on small matrices; then use LPCD/ICBQ/JointQ/CASA over a pinned text checkpoint only when the compute budget and evaluation isolation allow. All reported metrics are author claims, not local measurements.


### LFM3-1.7B-Zorai: backprop-free post-training candidate

[Derivative card](https://huggingface.co/mkurman/lfm3-1.7b-zorai), pinned HF revision `4e7f494205ad3f8463221dae7a2242a054860c63`; [upstream](https://huggingface.co/LiquidAI/LFM3-1.7B), current reference revision `7cc1515f8f952461f4b2a4da1ffdeb4df4e4727a` (not yet proven to be derivative's exact training parent). Hub metadata confirms 1,728,801,536 BF16 parameters in each; derivative tensor file 3,457,635,448 bytes. Upstream interleaves gated short convolutions and sliding/global attention. The derivative publisher reports 44.51→61.84 composite (+17.33 percentage points), HumanEval 31.2→84.4 and unclosed reasoning truncation 66→3%, 0.68% cumulative weight drift, 7.9h on RTX 3090 Ti and <=6.6 GiB peak VRAM. No independent replication; the card does not expose a complete optimization recipe or evaluation dataset manifest. Truncation improvements can confound skill gains, and these headline values are not interchangeable with full official benchmark results. Hub provider is not deployed for derivative.

**Admission gate:** pinned tree contains three custom Python modules, chat template and BF16 safetensors; no explicit LICENSE file or training/evaluation code in listed tree. Card invokes remote code and asserts inheritance of the base license; verify exact LFM terms, provenance, config and remote code before executing or redistributing. Do not execute arbitrary Hub code in credential-bearing environment. No download or inference performed.

**Experiment:** evaluate matched base and derivative (same verified architecture, tokenizer, template, precision, runner, stop handling, task budget, and reserved independently graded prompts), include thinking disabled/consistent stop ablation, report completion rate versus correctness conditional on completing, tool contract compliance, position-swapped decisions, failures/abstentions, peak memory and CPU-seconds per verified completion. If matching parent and license/code admission pass, inspect distribution of weight changes per tensor as a WSP observation, not proof of how training occurred. Compare ordinary symbolic specialists too. Begin with a short CPU smoke test; do not purchase GPU time without authorization.
