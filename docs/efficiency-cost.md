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
