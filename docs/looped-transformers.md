# Looped transformers and recurrent-depth reasoning

Maintainer requested this research topic on 2026-12-24 CT. It falls under Q01 (energy), Q02 (architecture), Q04 (critical thinking), Q06 (continual learning), Q07 (persistent work), Q08 (world models), Q11 (robustness) and Q12 (self-improvement). Prioritize in architecture discovery and X05; power measurement remains deferred.

## Research questions

- Can shared transformer blocks, repeatedly applied to latent states, improve reasoning at fixed parameter count? Does that advantage survive matched FLOPs, tokens, training data, inference time and memory?
- Can a small model learn to allocate differing numbers of loops to easy and difficult inputs, stop on independently verified success, and abstain when the maximum budget is reached?
- What is actually reused: weights, token representations, attention KV, or intermediate answers? Which resources remain proportional to loop count? What happens to convergence, accuracy and calibration outside the training loop range?
- Compare plain weight sharing, loop-index conditioning, structured residuals, partial sharing, and selective/token-wise refinement. Include fixed-depth untied and tied controls, recurrent/state-space alternatives, and ordinary external test-time search.
- Can latent recurrence work in combination with exact external memory, symbolic planners and independent certificates? Distinguish recurrent hidden state from durable or truthful memory. Looping does not by itself establish continual learning.
- What hardware kernels/checkpoints and cache representations allow local practical inference? No measured watts until the maintainer reopens X01.

## Initial alphaXiv discovery queue

These are titles/IDs returned by discovery, not reviewed findings or claims of superiority. Screen methods, limitations and original code before adopting a mechanism. Record the rest of the twenty candidates in D-20261225-03.

| First-pass priority | Paper | Review focus |
|---|---|---|
| 1 | [How to Loop Your Transformer: Loop Scaling, Specialization, and Parallel Inference](https://arxiv.org/abs/2610.40325) | Architecture and loop specialization |
| 1 | [ARLoop: Fully-Open Pre-trained Looped Transformers with Attention Residuals](https://arxiv.org/abs/2611.05234) | Verify checkpoint, license, runtime, and matched baseline |
| 1 | [SMELT: Scaling Laws for Compute-Matched MoE Looped Transformers](https://arxiv.org/abs/2609.01343) | Compute-matched comparisons |
| 1 | [Depth Is Not Enough: Compositional Generalization in Looped Transformers](https://arxiv.org/abs/2612.12889) | Negative evidence; transfer to novel compositions |
| 2 | [SwiftLoop: Selective Refinement for Adaptive Implicit Reasoning in Looped Transformers](https://arxiv.org/abs/2611.31481) | Adaptive inference and stop policies |
| 2 | [Breaking the KV Cache Bottleneck in Looped Transformers with Shared Token Latents](https://arxiv.org/abs/2611.39694) | Memory/cache scaling |
| 2 | [FlashLoop: Fast and Memory-Efficient Looped Transformers via Lazy Updates](https://arxiv.org/abs/2609.29812) | Implementation efficiency |
| 2 | [Looped Transformers: Architecture, Training, and Inference](https://arxiv.org/abs/2611.35712) | Landscape and primary references |

## Reviewed evidence

[First evidence review](looped-transformers-first-review.md) covers ARLoop, SMELT, and Depth Is Not Enough, with source results, negative evidence and pinned candidate checkpoint metadata. Source code and configs verified; weights/inference pending.

## Candidate experiments (not yet registered or executed)

1. Inventory open checkpoints and inference code; authenticate revision, license, local resource requirement and configurable loop depth. Prefer model/runtime already supported or a small fully open checkpoint within available CPU/RAM. No paid training or heavy model download without a useful bounded objective.
2. Freeze resource budget, evaluate a single checkpoint at 1/2/4/8 loops or its documented supported depths, and a matched-size fixed-depth model where comparable. Record exact solver-graded reasoning, novel composition and planning tasks, pass-level confidence and errors, peak resident memory and wall time, generated tokens, attention/cache dimensions. Do not confuse fewer parameters with less work.
3. Calibrate stop/continue/abstain rules on validation data, freeze thresholds, then test disjoint cases with a fixed maximum loop count, fixed-depth same-checkpoint baseline, and cheap deterministic tool baseline. Include cases where more loops degrade correctness; independent verifier must reject invalid conclusions and certificates.
4. Only if this demonstrates utility, test integration with the project's exact memory, symbolic reasoning and durable action components. A neural candidate still cannot authorize an effect; reserve final acceptance for source-bound verification and current review.

Falsification: looped architecture fails the efficiency hypothesis if better scores require more effective compute than the credible fixed-depth alternative, or if extra loops drive confidence without raising independently accepted quality. Keep negative results. No broad capability or 20 W claim from these tests.

See [TALA and KV-cache research resources](kv-cache-research-resources.md) for the primary review of shared token latents across recurrent depth and the serving/evaluation alternatives; no local TALA model execution has been established.

## Elastic latent recurrence and Dory2.0 (December 2026)

See [ELR primary review and released Dory2.0 candidate](elastic-latent-recurrence.md). Delayed mixed-depth training preserves near-baseline one-loop quality; extra loops improve aggregate scores, while last-loop KV may introduce timeout failures that score-only comparisons miss. Compare actual accepted-task cost, not token throughput alone.

- [GLM-5.4 dual-bank architecture](glm-54-loop-transformer.md): fixed two-pass shared middle block, gated residual update, global first-pass latent KV and second-pass sliding window, first-pass sparse-index reuse. Source-reviewed flagship design, not local inference.

### Communicating transformer states (NNT)

[Hamdi and Sasano, Neural Network of Transformers (2026-12-24 preprint)](https://www.alphaxiv.org/abs/2612.nnt), §§3–5, Tables 1, 2 and 6. A grid of recurrent cells each maintains a token-indexed state, updated synchronously with own state, below-cell state, bottom-layer input reinjection and learned same-position messages. Static scalar copies across ordered cells plus low-rank corrections (not a strictly low-rank channel); shared block across 64 cells or separate blocks. Top states averaged for output. Training samples pass count; all cells execute, so parameter saving does not imply FLOP saving.

Matched schedule and new-seed sorting at length 50, trained lengths 4–16: 57K shared NNT 93.3% bit accuracy vs 232K LT-12 80.3%; addition length 20 93.4% vs 72.7%; reversal 89.7 vs 85.7, no detectable difference from LT-12. First cohort exact reversal only 2.5% vs DNC 96.1%, so bit accuracy is not exact reasoning. Separate-block time-stepped parity reached ≥99% up to 1,000 tokens on all ten evaluation seeds; strong loop nine, LSTM also near perfect. Shared parity block and channel removal degrade performance. GPU sorting measurements for gated shared grid vs LT-12: 330.4 vs 203.2 MFLOP/ex, training 54.6 vs 437.7ms per step, peak 2079 vs 674 MB, batch-256 inference 186 vs 134.5ms and 1154 vs 72 MB. GPU parallelism explains wall-time advantage; CPU cost must be measured. At GPT-2 small scale, 3.156 vs 3.179 validation nats with learned cross-layer skips at training compute within 2.2%; no detectable gain over 21-layer with skips or without skips. No general broad task or retention claim.

**Revisit (2026-12-28, Tables 1, 5, 6, 13, §3 and Appendix C):** The shared 57K grid is 93.3/93.4/89.7% bit accuracy versus the stronger 232K LS-18 loop's 79.7/72.5/85.0 on the three main tasks, significant on ten fresh seeds. Sorting emits only the four lowest-priority 4-bit values, not a full permutation. Appendix C reports 84.4% entirely correct *items* vs 59.9% for LT-12, not full-list success. The main grid uses fixed-open gates, full-state scalar copies plus local rank-one corrections, not content-dependent expert routing. Different latent streams emerge with learned edge corrections and separate dropout. Twelve synchronous passes execute 64 cells each, so there are 768 cell-block invocations despite a single unique block. A flat multi-stream control that matches stored values and approximates FLOPs uses 1,040 values/token vs 1,024 for the grid; a single mixed-state block stack is not the same as individually updating each stream.

At roughly equal sorting training FLOPs (330.4 vs 338.7 MFLOP/example), the shared grid vs 20-pass loop in Table 6 has 54.6 vs 768.7 ms/train step, 14.6 vs 224.0 ms for a single inference sequence, but 1,154 vs 72 MB allocated at batch 256. The 20-pass timing control is not the LS-18 accuracy comparison; do not attach its timing to LS-18 scores. Even at 42M non-embedding parameters the language-model grid with skips is 116K vs 554K training tokens/s for a 12-layer skipped model (377 vs 381 MFLOP/token); at 94M, 58K vs 769K tokens/s (753 vs 770 MFLOP/token). With matched compute and cross-layer skips, 94M NNT 3.1563 nats/token is not detectably better than the 21-layer baseline at 3.1528. Neither model's small loss difference establishes downstream reasoning capability. These tradeoffs make a CPU implementation and a compute-matched per-stream update ablation higher priority than scaling the grid directly. At 13M, stronger tuning removes the addition and reversal advantage, and both models' extrapolation worsens.

Follow-up design: treat the communicating states as one neural computation, not a team of independent language-model agents. Compare (1) tied single-state loop, (2) multi-state mixing with identical stored values, (3) per-state shared block with no cross-cell links, and (4) per-state shared block with static links, including dense scalar-only versus low-rank correction. Freeze a small synthetic train/dev split and unseen lengths, compare exact complete output and bit-level diagnostics, count block invocations and full FLOPs separately, and record CPU time, peak memory, and convergence across seeds. Match both a total block-evaluation budget and, in a separate condition, unique parameter budget; adaptive halting and dynamic sparse links are later hypotheses, not attributes of the reported model. Verify the deterministic exact baselines first. No local reproduction yet.

Lab direction: test small 2×2 shared-state cell recurrence vs single-state loop with same block evaluations, parameter-matched and compute-matched controls, message/no-message and input reinjection ablations, held unseen lengths and two task families; report exact outcomes, CPU and RAM, including all states, not just weight size. Exact symbolic baselines essential; no language-model performance inference from toy parity.

## Marlin: Recurrent KV Memory for Looped Language Models (2026-12-27 review)

[Primary preprint](https://arxiv.org/abs/2612.39723v1). Manifold-aligned recurrent virtual KV registers. Matched fine-tuned native baselines 0% strict unseen two-hop (243 cases, atomic facts memorized); Marlin 95.5–99.6% across Ouro 1.4B/2.6B, Huginn 3.5B, Dory1.0 4B. Dory 98.4% using 72 vs 96 blocks. Ouro 1.4B single-slot zero-aux + prompt dropout 85.2%; 100-hop fixed-slot Markov walk 100% with externally known hop count. H100 15–22-token prompts, M=4 6.3–7.0× faster than fixed 24-token explicit CoT, not faster than native no-CoT in the same setting. GSM8K 21.0 vs fine-tuned native 20.2%, p=.665; CRUXEval 33.0/39.5 vs 37/44 native.

**Limits:** Parameter-free mechanism but requires fine-tuning: 68,580 Balesni training examples including 13,500 direct two-hop; 1 epoch. Atomic edges of test graph known in training. Finite Markov walk externally given depth, not general planning. Prefix insertion requires recomputation and invalidates ordinary prefix sharing; suffix trades accuracy for reuse. Fixed slots truncate math/code; Greek overfit, sparse SOCRATES coverage, unmasked Wikipedia swap only 7.1%. Dory1.0 is not Dory2.0; code promised on publication, not verified released.

**Next test:** Prototype independent soft-decode and virtual-register ablation only in isolated tiny model; compare raw vs projected states and prefix/suffix and hard explicit bridge; split entities and include branching, externally supplied vs learned stop. No claim frozen-weight benefit or affordable fine-tuning on current CPU.

## Good Readers Can Be Poor Writers: KV Cache Reuse in Looped Language Models (2026-12-27 review)

[Primary preprint](https://arxiv.org/abs/2612.41143v1). Writer-aware KV prefix equivalence and read-only terminal reuse. Frozen Ouro 1.4B MMLU-Pro 1,280 items: two-slot 1133 vs 1222 +4.38 pp native-prefix evaluation but −8.04 pp on own prefixes. Ouro 2.6B +5.74 vs −2.91 pp. Prefix class count 2R−3 for stated two-slot parallel policies. RTR-RO exact arithmetic prefix invariant under stated architecture; 2.97× prefill and 72→24 GiB across depth branches reported. On 935 GSM8K requests: 1/s native cap512 timely 724 vs RO depth8 native prefill 546; final 724 vs762. At 4/s timely 617 vs247. Shared MuSiQue mixed-depth prefix hits 20→64/64; p95 TTFT 5.36→3.24s, both 17/128 correct by 15s.

**Limits:** Exact prefix reuse proposition assumes fully looped causal attention, no depth-dependent post-loop attention or additional persistent recurrent/conv state, deterministic partition-independent operations; mixed precision may change trajectories. Not directly valid for Dory2.0 hybrid; no blanket memory savings for hybrid state. Ranking must rebuild each prefix, compare actual generation and timely outcomes rather than option logits only. Extra depth weakens deadline performance even if eventual accuracy improves.

**Next test:** Repository code lead https://github.com/ElementQi/looped-kv; inspect before executing. First independently test cache class key and read-only branch equivalence with small deterministic recurrent causal fixture, include overwrite and hybrid counterexamples; then repeat on frozen compatible attention-only checkpoint.

**Local follow-up, not model replication:** [X379](../runs/X379-dev-001/README.md) found a single-layer boundary: no slot-only false compatible pairs, 3,396 overpartitioned writer-aware comparisons. [X380](../runs/X380-dev-001/README.md) used two layers per loop, reducing 3,396 incompatible slot-only pairs to zero over 18,244 comparisons. Six pure read-only extensions match; six terminal-overwrite and six hybrid persistent-state controls differ. No trained-model accuracy, speed or RAM evidence; the paper remains a candidate for full model trials.

## Do loops count as reasoning steps? (December 2026)

[Zhu et al., arXiv:2612.25599v1](https://arxiv.org/abs/2612.25599v1), §3–6 and Appendix A, compare eight pretrained looped checkpoints. Later loops generally sharpen candidate predictions rather than acting as individual reasoning operations. For 128 GSM8K questions, variable-loop Inkling-V answered 44/64/56 correctly at one/three/five loops without written reasoning; with 192 reasoning tokens one/three answered 98/111, and unrestricted reasoning reached 120/119. At matched estimated compute, added text reasoning typically beat extra recurrence; tight output limits favor recurrence.

On BF16 L20X GPU serving, mid-depth speculative drafts reduced single-request time per token 8–37%, while five checkpoints slowed 6–12% at maximum shared concurrency. Later-loop cache sharing improved throughput in 23/24 resource settings, but the first-loop cache cost 5–48 accuracy points; later-cache quality still varied. The paper uses Dory **1.0**, not our Dory2.0, and the variable-loop Inkling checkpoint differs from our fixed-loop Mini. No CPU or power replication. See records P-loops-reasoning-steps / T-loops-predictive-refinement.

Proposed controlled test: on fresh text reasoning cases, compare depth, explicit reasoning budget, and exact solver/tool routing with matched CPU time and accepted-answer count; inspect completion and invalid-response rates, not just the token stream. First, retain exact per-loop KV as control. A stable top token is not sufficient to skip later context computation, since later tokens use late-loop states. Do not interpret hidden-state convergence as correctness.

## Loop-aware serving (December 28 review)

See [looped and hybrid serving](looped-serving-frontier.md) for five primary-source reviews covering per-cell precision, loop-axis vector quantization, prefill exit, two-dimensional speculation (including Inkling 2 Mini), and recurrent/attention state division. Separate target equivalence, task quality, cache payload and actual process memory.

- [LoopyConvNeXt shared-block review](loopy-convnext-review.md): matched-depth weight reuse and alternating versus grouped schedules; arithmetic replay of author archive, no language-model replication.
