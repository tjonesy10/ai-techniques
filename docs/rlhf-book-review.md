# Post-training reference: Nathan Lambert's RLHF Book

Reviewed 2027-01-02: [book](https://rlhfbook.com/), [course](https://rlhfbook.com/course), [pinned companion code](https://github.com/natolambert/rlhf-book/tree/2760098bdbe6f1d698fea9e6857a19d71fe00fb5/code). P-lambert-rlhf-book. Educational reference, not independent proof of a training gain. Site last built 2026-12-28. Source pin 2760098bdbe6f1d698fea9e6857a19d71fe00fb5; reviewed selected sections of chapters 3, 6, 7, 9, 12, 14, 16 and code README. No third-party code run or training performed.

## Lab priorities

- **Ch. 9, rejection sampling:** compare training on reward-selected versus randomly selected completions from a common frozen rollout cache. This is an especially useful economical baseline before RL.
- **Ch. 12, self-distillation:** student-generated trajectories with a demonstrated correct sibling as teacher context; log prompts skipped because no correct sibling exists, as well as all rollouts and teacher costs. A low training loss cannot establish generalization.
- **Ch. 6, policy gradients:** distinguish RLOO, GRPO and PPO; record policies/logprobs and backend identity. Score centering is a proposed mitigation for sampler/trainer drift, not a substitute for exact policy accounting.
- **Ch. 7 and 14:** independently check final answers, reward gaming and length/cost; optimization cannot turn a proxy into a guarantee.
- **Ch. 16:** vary the harness separately from weights; document sandbox, prompt, tools, decoding and contamination controls.

The companion provides small reproducible recipes (OLMo 2 1B SFT, reward models, string-reversal GRPO and on-policy self-distillation, direct preference alignment and GSM8K rejection sampling). Author uses DGX Spark; no GPU foothold or CPU feasibility established for those exact recipes. Treat code as a reference, assess dependencies and licenses before execution, disable external telemetry unless authorized.

## Comparison to our direction

Prioritize a matched frozen rollout cache and exact checker on a fresh text/relational task. First compare untouched model, frozen model with explicit executable intermediate state, and independently selected demonstrations. Only if an adequate verified success pool and affordable training backend exist, preregister SFT on random vs verified comparable samples and a separately budgeted GRPO or self-distillation arm. Retain weight-space updates and ordinary symbolic programs as separate comparators, not equivalent to gradient training. Account for discovery, rollout, verifier, discarded examples, optimizer and evaluation work. Assess out-of-family generalization, held-out capabilities and refusals; fail closed if success requires reward manipulation. No new training run authorized by this review.
