# Decision models and hybrid decision systems

Maintainer priority, 2026-12-24 CT. Linked questions Q02, Q04, Q07–Q12. Distinguish modern single-pass decision models (such as Jev-style candidate scoring) from Decision Transformers, learned policies, classical decision theory and planners; each has different outputs and training assumptions. A language model's ability to describe a decision is not evidence that it makes a good decision.

## Research questions

- When can a model score explicit alternatives in one pass instead of generating an explanation? Compare to sparse classifiers, calibrated retrieval, utility models and exact rules.
- How should a decision model select which model/tool/agent to invoke, whether to deliberate more, stop, ask, or abstain? Optimize verified utility minus measured latency/resource/review cost; distinguish uncertainty from predicted reward.
- Can language or diffusion models generate diverse candidates, decision models rank them, a world model predict consequences, and a symbolic verifier enforce constraints? Can a decision model select between independently generated plans instead of replacing the planner?
- Compare direct classification, contextual bandit, offline RL, learned value/policy, decision transformer and bounded search where task assumptions match. Keep action authorization and factual verification separate from rankings.
- Test sensitivity to ordering, paraphrase, missing correct alternative, distractors, disagreement, novel domains and distribution shift. Confidence is not approval; do not promote a fast judge until it catches deliberate invalid actions and unsupported claims.

## Initial alphaXiv screening queue

Discovery D-20261225-04; titles below are leads, not reviewed results. Prioritize these and compare with conventional decision models:
- [Large Decision Models: Repurposing Large Language Models as Single-Pass Decision Makers](https://arxiv.org/abs/2610.15501)
- [General Decision Models: Benchmarking and Insights Beyond Jev](https://arxiv.org/abs/2610.03935)
- [JevAgent: Bringing Decision Models into Agent Systems](https://arxiv.org/abs/2612.26255)
- [Decision 1.0: Towards Open Decision Foundation Models](https://arxiv.org/abs/2611.18629)
- [Reducing Order Sensitivity in Decision Models](https://arxiv.org/abs/2611.31174)
- [Decision Models Are Fast but Lenient Judges](https://arxiv.org/abs/2612.12159)
- [JevPTS: Prefill Time Scaling for System-1 Decision Models](https://arxiv.org/abs/2612.15110)

## Candidate experiments (not executed)

1. Review primary methods, open checkpoint and option score interfaces; pin compatible weights/runtime before calling it deployable.
2. On disjoint intent and verified action-selection fixtures, compare calibrated cheap gate, generative model, decision model, and decision model plus symbolic gate. Use identical options (including none), freeze thresholds, rerandomize option order, test hidden valid option and all-invalid sets. Measure correct accepted choices, false acceptance, abstention, calibration, latency and memory, not only ranking accuracy.
3. On a multi-stage planning task, compare fixed routing vs decision-based allocation across cheap rules, looped model, non-autoregressive proposal generator and deliberative planner; cap total calls, tokens, time and retries. Score full trajectories and invalid effects independently. Only advance if component adds utility over simpler alternatives.

Power measurements remain deferred; no claim from model parameter counts.

## Decision Assistants: use predictive consequences, not automatic choice

[Goel et al., Decision Assistants v1](https://arxiv.org/abs/2612.37771v1), [project](https://decision-assistants.com), [dataset](https://huggingface.co/datasets/shash42/decision-assistants). Train a forecast writer to anticipate consequences of a specified action, while decisions remain preference-dependent. Separate reader gets writer prose and hidden downstream questions, predicts category probabilities. Reward mean 2p_true − sum(p_k²) (quadratic proper score, called Brier skill in paper; uniform has nonzero score). Downstream questions generated without knowing eventual reference outcome; separate source resolution chooses supported label or drops unresolved. Train reader Haiku 5.5, held evaluation GPT 6.2 Sol, auxiliary writing quality penalty. 19,500 train decisions through Q2 2026, Q3 development, 1,950 Q4 test (650 each personal/public/scientific) curated after training, beyond Inkling 2 cutoff. Reader is a proxy for utility, not an authorization system.

Author reports Mini direct MCQ Brier skill .305→.354 and structured forecast .253→.350; low-effort reader updated beliefs −2.5→+2.8pp; high-effort reader updates could be harmed. Qwen 4 35B output mean 685 words initially, 449 without rubric, 285 with rubric at similar reported score. Figure 8 outcome-SFT harms calibration, privileged rewriting/OPSD give only modest gains, direct MCQ RL second to reader outcome reward. Trained Small reportedly best overall at substantially lower quoted per-query price than some frontier models; this is not measured full life-cycle cost, training, reader or human decision value. Public/personal training transfers between each other but not science; frontier still strongest on scientific outcomes. Realized actions selected rather than random: cannot identify counterfactual effects. No longitudinal human decision study; some general capability loss, evaluation awareness and strategy to recall training-era outcomes.

**Lab adaptation:** use only public scientific/policy outcomes or synthetic exact simulated outcomes first (avoid collecting personal posts unnecessarily). Freeze earlier decision-time features, independent question variants and outcomes, require calibrated forecast of each feasible action conditional on stated assumptions; compare marginal/climatology, exact simulator if available, frozen direct decision model, prose+small reader, structured probability output. Evaluate proper scores, coverage on unknowns, actual downstream decision utility under a specified preference separately from prediction calibration, CPU/correct, confidence and reader corruption. Model must not label a guessed alternative as observed; counterfactual claims require separately identified evidence or simulator assumptions. Record reader cost and whether information improves an independent low-budget reader versus the reader alone. No real-world action or retraining without appropriate authorization and validation.

## DECIBEL: probabilities themselves require invariance tests (2026-12-24)

[Primary paper](https://arxiv.org/abs/2612.41429v1) · [DECIBEL audit code](https://github.com/DECIBEL-Audit/DECIBEL). Author-reported, not locally reproduced.

The authors audit seven cues across 20 decision models, matching 19 with seven underlying models. Perturb one detail at a time while holding task evidence fixed, and align option identities across reordered requests. For hidden authorship, estimate preference beyond the judge/generator effects measured on unrelated model pairs.

- Reversing two long answers moved the assigned probability 14.40 percentage points on average; short verdicts 1.62.
- An authority endorsing the wrong answer on FinQA reduced mean accuracy from 78.6% to 53.3%; ContractNLI from 93.1% to 83.9%. Among five models based on Qwen3.5-9B, misleading financial-cue accuracy ranged 4.7–100%.
- Jev 1.13 moved 39.59 pp toward misleading semantic option names. Use neutral IDs, evidence-grounded descriptions and counterbalanced order.
- IFBench both-pass pairs showed 3.2 pp excess preference for own backbone; this remained even when its answer failed instruction checks. Separate generator and judge family where feasible but verify independently.
- Jeff-1.0-Medium's aggregate FinQA accuracy barely changed (58.8→57.5%), yet 37.8% of individual judgments flipped. Average calibration alone is inadequate.

**Lab protocol:** extend decision-gate benchmarks with paired option swaps, neutral labels, misleading endorsements that add no evidence, and blind attribution. Compare single pass, counterbalanced probability averaging, and a selective disagreement gate under frozen thresholds. Measure per-case false action/hold, flips and worst subgroup, calibrated Brier score, verification coverage and full time/cost per accepted result. Neither a high probability nor agreement is authority. Recheck exact constraints and source-backed facts independently. English binary tests do not establish multilingual, multi-option or live routing robustness. DECIBEL sources have mixed terms (including noncommercial restrictions); don't redistribute raw cases indiscriminately.

## Trajectory geometry as a selective-verification signal

[Primary paper](https://arxiv.org/abs/2612.40886v1), states TMLR publication August 2026 (arXiv v1 December). On 2,800 traces for 600 grouped problems, engineered sequence features scored .754 balanced accuracy vs length .589, mean-pooled embeddings .711, model identity .677. A sequence model reached .83; sentence-order shuffling reduced score .081 while matched capacity added .005. Reranking yielded 88.8% vs majority 83.5%, but choose strongest model 91.0%; held-out benchmark transfer roughly tied majority. PrOntoQA corrupted supplied gold required independent deduction (223/1,000 relabeled). Use only a signal to prioritize independent checks. Try Dory/Inkling on held-out formal tasks with visible outputs, compare length/identity/confidence, cheap lexical and geometry, and independent proof validation under matched CPU; do not treat coherent traces as truth.

### [SARAF: Review-guided Sequence Augmentation with Reasoning and AI Feedback](https://arxiv.org/abs/2612.40880v1) (2026-12-24)

Author-reported only (§§3–4, Tables 1–2). NDCG@10 None to SARAF: Beauty .3422→.3537, Toys .3281→.3375, Yelp .6298→.6504; random augmentation worse. Fine-tuned Llama3.1-8B with SFT, rationale supervision and DPO from SASRec-ranked candidates.

Mechanism: Task-ranked reverse sequence augmentation using text-derived aspects and DPO. Gemini review extraction, Gemma27B explanations, 80GB A100/H100 training, recommendation model labeling; full cost unreported.

Limits: Author reports train-only augmentation but review feature timestamps must be independently audited; per-user leave-one-out not global temporal split. Fictional history is not memory, rationales not causal evidence, final prediction gains modest and not general preferences.

Lab implication: Sparse sequence prediction; evaluate past hypotheses as synthetic augmentation only. Implementation lead: Paper includes dataset links and prompts; code availability not verified.

### Self-decision distillation (SDD / PostOpt)

[Primary paper, arXiv:2612.41022v1](https://arxiv.org/abs/2612.41022v1) describes a common causal prefix containing the options, isolated parallel option replay at equal position, and a shared linear readout. Auxiliary option-conditioned rationales and bottleneck tokens are used during adaptation; the generation head is unnecessary at inference. This differs from frozen-weight prompting. The authors report option-order errors of 3.3% versus 19.3% for logits, and a domain-trained Qwen3-4B decision specialist averaging 71.2 versus a zero-shot frontier comparator's 68.9 on nine games. Median warm single-request latency is 187.7 ms vs 7,461 ms; the reported $0.0312 vs $8.86 per 1,000 decisions is an occupied-GPU versus API estimate excluding training. Domain training, hardware, and price boundaries differ; neither result establishes general superiority or calibrated authorization. OOD SummEval error worsened from .763 to .779.

**Lab hypothesis, not reproduction:** compare the existing Dory and Inkling direct choices against a frozen-feature shared option head, compact specialist and exact policy baseline on disjoint task splits; then separately ablate supervised adaptation and training-only rationale loss. Permute option order and label count, include absent prerequisites and unknown actions, measure abstention, accepted decisions per CPU-second and all failures. Use the specialist to propose bounded actions; exact authority and evidence checks remain independent, and unresolved cases escalate. See P-self-decision-distillation / T-self-decision-distillation.

## Bottleneck Certificates: Counterfactual Distillation for Readiness-Aware Long-Horizon LLM Agents (2026-12-27 review)

[Primary preprint](https://arxiv.org/abs/2612.38589v1). Grounded prerequisite counterfactuals for readiness distillation. 2,643 state–condition pairs macro real-completion gain 14.8 points vs +1.1 matched control. Qwen3-4B across task suites success 38.1% GRPO, 39.4 productive 1.25× GRPO, 43.5 productive CREDIT, 46.1 bottleneck distillation at 1.25× theoretical FLOPs. Premature 20.2→5.9; same privilege direct condition distillation 43.1 success/10.9 premature vs 46.1/5.9. RTA–PCG ranking rho .66 (CI .61–.70), not perfect. LLM proposal + verifier candidate/status F1 96.8/97.4, 29 human min/domain vs 205 manual; excludes reusable framework.

**Limits:** Certificate-only counterfactual is not actual state transition or permission. Surrogate imperfect; errors grounding degrade outcome. Main baselines unequal certificate privilege; controlled table and extra-rollout baselines partly address. Eight H20 GPUs and ~110 platform hours; theoretical FLOPs not observed time. Task success below half; no claim generic readiness or provenance correctness. Human time excludes shared framework. Needs authenticated external authority independent of policy.

**Next test:** Build on X377 route readiness: candidate static criticality versus verified route-completion counterfactual prioritization under observation costs, alternate routes, false SAT and missing prerequisite tests. Compare exact eligibility gate and cheap heuristic without training first; keep proposed completion distinct from executed effect.

## December 29 ten-seek synthesis

[Independent evidence packets](research-scans/2026-12-29-ten-seek-decision-models.md) and [Sol 6.2 xhigh synthesis](research-scans/2026-12-29-sol-decision-synthesis.md): begin with grouped SWE-Decision proxy routing. Prioritize simple history estimates and shared candidate scoring; add recurrence or sparse weight-space heads only when matched-budget evidence warrants it. Gold winner labels and teacher-soft targets are distinct from execution success. Keep revision-aware state, authority, budget and independent acceptance outside the learned ranker.
