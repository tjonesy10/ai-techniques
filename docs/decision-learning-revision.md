# Decision learning, reveal orders and world-model revision



Primary-paper scan, 2026-12-28 UTC. These are source-reported findings, not independent reproductions. No power measurements or paid experiments.



## [LingDT-Decision-Extract: Unified Multi-granularity Learning for Direct Decision Models](https://arxiv.org/abs/2612.26357v1)

**Mechanism:** Single-pass candidate and source-span decision heads. Input: Text with explicit dynamic extraction targets or candidate labels. Output: Candidate scores or source character spans with target IDs.

**Reported evidence (§4.1–4.3, Figures 6–7, Abstract, §6):** Ten extraction benchmarks; twelve single-choice benchmarks, Qwen3.5 4B/9B/27B and Ling-3.0-Tiny. Joint SFT 4B non-competitive UniDecision strict Macro-F1 80.13, Micro-F1 76.93, versus generative 27B 65.07/70.46 and generative 4B 46.09/52.42. Shared vs separate decision-head macro-F1 gap reversed from −1.88 to +3.27 pp with joint SFT. Structured post-training across eight 4B/Tiny settings improved macro-F1 3.24 pp and single-choice accuracy 0.57 pp on average.

**Limits:** Extraction sets used both for checkpoint selection and reported scores, so not independently held out. Sequence choices were not used for SDPT checkpoint selection. Competitive labeling cannot represent cross-target overlap. No measured end-to-end CPU or cost comparison here; extraction does not establish truth, authority or unambiguous intent.

**Lab implication:** Compare span candidates on frozen fresh text with exact source char offsets, overlapping roles, no-match and revisions; independent typed authority remains mandatory. Compare inexpensive lexical and small tagger baselines.



## [Flexible Reveal-Orders for Reinforcement Learning of Masked Diffusion Language Models](https://arxiv.org/abs/2612.35007v1)

**Mechanism:** Confidence-weighted reveal-order sampling for diffusion RL. Input: Masked diffusion model, rollout, confidence scores, temperature. Output: Order-sampled RL likelihood surrogate.

**Reported evidence (§1, §4–6, Table 1, Appendix C.1–C.4):** LLaDA, GSM8K, MATH, Countdown, Sudoku; 128/256/512 generated lengths. At length 256 ELBO baseline Countdown 71.5% gained 7.58 pp and Sudoku 83.8% gained 5.17 pp; trajectory baseline Countdown 41.3% gained 11.5 pp, but Sudoku at length 128 declined 0.5 pp from 90.6%. Confidence-weighted distribution interpolates between uniform and single-order gradients; six of eight ELBO and all eight trajectory unseen-length evaluations improved. Author reports matched model evaluations.

**Limits:** No universal temperature; approximate posterior gradient reference effective sample size 15–30/64. Rerun baseline with same segmentation, not headline across papers. Matched model evaluations not measured wall watts or CPU runtime; test-checkpoint appendix is optimistic and excluded. ICLR 2027 acceptance indicated by manuscript, not independently confirmed.

**Lab implication:** Use small exact categorical masked sequence tasks to compare uniform, confidence and realized order against enumerated posterior; measure total evaluations and actual independent validity rather than assume likelihood proxy improvement transfers.



## [ShiftBench: Why the Type of Shift Matters in Continual Reinforcement Learning](https://arxiv.org/abs/2612.33029v1)

**Mechanism:** Shift-stratified continual RL and replay evaluation. Input: Sequential task stream separated by reward, dynamics or game change. Output: Phase-end and final retained returns by shift and observation regime.

**Reported evidence (Tables 8–9, 12–14, 16–19; Appendix F):** Craftax reward/environment shift and MinAtar; five seeds; 256-unit LSTM, L40S. Task-aware disjoint-reward phase-end success PQN 0.55 vs Replay 0.74 and final 0.04 vs 0.43. Task-aware cumulative reward final PQN 1.06, Replay 1.05, EWC 0.81 (reset-normalized). Task-agnostic environment-shift final normalized PQN 0.68 vs Replay 0.90. Task-aware MinAtar EWC improved final 0.12→0.35 with phase-end 0.99→0.47. Median elapsed seconds per million primary frames per seed for five-seed GPU job PQN 39.6, Replay 40.3, DCEO 59.0.

**Limits:** Games, not text workloads; fixed five seeds, replay capacity and EWC penalty not broadly tuned. End-of-phase versus final and raw success versus normalized return not interchangeable. 135–240 million primary frames per seed plus evaluation; elapsed seconds per million is five-seed shared GPU job, not one independent GPU-second. Code promised, not checked.

**Lab implication:** Prioritize shift-stratified text workflow evaluation separating changed goals, transitions and authority from new domains, with explicit known/unknown boundaries and retained previous cases. Exact source/revision controls are independent of learned adaptation.



## [Decision-Aligned Reinforcement Learning for Time-Series Foundation Models](https://arxiv.org/abs/2612.03928v2)

**Mechanism:** Train forecasting via black-box decision-cost queries. Input: Historical series, fixed decision rule and cost function, pretrained quantile forecaster. Output: Median forecast adapted to downstream decisions.

**Reported evidence (§3.3, §4.1–4.5, Tables 4–5):** Moirai 2.0 and Chronos-2; staffing, cloud allocation, generator commitment; chronological splits. Mean decision-cost reduction vs base 25.8% for QGE compared with 7.0% predictive fine-tuning and 15.6% piecewise-linear sampling. QGE cloud cost −44.7/−50.7%, staffing −26.2/−26.6%, generator −3.1/−3.2%. Overwide exploration κ=4 increased cloud cost 2.9/3.0%. Median deployment requires no sampling.

**Limits:** Specified operational costs evaluated retrospectively on measured series, not realized deployment savings. Single median path rather than calibrated distributions; changing cost preferences requires separate adaptation, and overwide exploration hurts. No independent replication or power measurement; deployment unchanged but training samples and cost-query expense still count.

**Lab implication:** Start with frozen forecast, exact decision rule and tunable quantile/bias baseline; compare on chronological held-out costs and constraints, not prediction error alone. Only adapt weights after fixed-policy baseline fails.



## [Code2Anything: Agent Harness and World Model Co-Evolution](https://arxiv.org/abs/2612.32888v1)

Conceptual primary review, abstract and Figure 1. The paper differentiates revisions to executable predictions from changes to evidence-collection and action procedures. It explicitly identifies matched model-only, harness-only and joint-revision comparisons as future work rather than demonstrating a general joint-improvement result. No numerical evidence entered. For our runtime, keep candidate state-model and candidate harness revisions separately versioned; verify each with out-of-sample observations and authorization invariants. Test the joint update against both single-update arms, preserving rollback and independently scored outcomes. No autonomous modification of the trusted verification kernel.
