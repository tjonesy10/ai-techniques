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
