# Reinforcement learning research map

Status: agenda, not a claim of exhaustive literature review or verified implementation. Reinforcement learning (RL) is a family of objectives, data regimes and algorithms, not a single architecture. Map overlapping axes instead of assigning each algorithm to one mutually exclusive bucket. Start from [Sutton and Barto's foundations](https://mitpress.mit.edu/9780262039246/reinforcement-learning/), [offline RL](https://arxiv.org/abs/2005.01643) and [Decision Transformer](https://arxiv.org/abs/2106.01345); use alphaXiv to expand primary source coverage and record evidence, limitations and artifacts before claiming results.

| Research axis | Families / examples to investigate |
|---|---|
| Interaction and data | Multi-armed/contextual bandits, online, offline/batch, offline-to-online, off-policy/on-policy, replay, demonstration-assisted, model-generated trajectories |
| Estimation and optimization | Dynamic programming when dynamics known (planning baseline), Monte Carlo, temporal difference, SARSA, Q-learning/DQN, eligibility traces, policy gradient/REINFORCE, actor-critic, PPO/TRPO, SAC, TD3, approximate and distributional value methods, evolutionary policy search as adjacent baseline |
| Environment models | Model-free, model-based Dyna, symbolic or neural world model, latent dynamics, planning/search/MPC hybrids, learned simulators, uncertainty-aware simulation |
| Time and structure | Episodic/continuing tasks, finite/infinite horizon, partially observed/recurrent policies, hierarchical RL/options, goal-conditioned RL, successor representations, temporal abstraction |
| Reward and feedback | Sparse/dense, reward shaping, intrinsic motivation/curiosity, inverse RL, imitation/apprenticeship (adjacent), human/AI preference feedback (RLHF/RLAIF), verifiable rewards (RLVR), outcome/process rewards, direct preference optimization as non-online-RL comparator |
| Exploration and robustness | Optimistic and Bayesian exploration, entropy, uncertainty, conservative offline RL, constrained/risk-sensitive/robust RL, distribution shift and reward specification |
| Multiple agents | Cooperative, competitive and mixed games, independent learning, centralized training/decentralized execution, value decomposition, self-play, hierarchical multi-team coordination and credit assignment |
| Transfer and learning over time | Multi-task, meta-RL, continual/lifelong RL, curriculum, skill discovery, transfer, policy distillation, model reuse and regression checks |
| Policy representations | Tabular, linear, tree/symbolic, deep neural, recurrent/looped networks, transformers including return-conditioned decision models, diffusion/non-autoregressive policies, modular ensembles |

## Evaluation and integration

The first useful experiments need not train a large model. On finite benign decision tasks with exact solvers, compare deterministic planner, contextual bandit, tabular SARSA/Q-learning, model-based planner with learned transitions, and a lightweight return-conditioned policy. Freeze task families and unseen seeds; separate training and evaluation, use multiple seeds, log reward and independent success, visits/samples, decisions, delay, CPU/GPU time, peak memory, cost and failure recovery. Compare matched interaction and computation budgets; test stale observations, distribution shift, sparse rewards, terminal failure and opportunity cost. Include simple supervised and hand-coded policies and an oracle upper bound. No live autonomous exploration: external actions remain subject to independent evidence and authorization. Test hybrid policy selection, symbolic memory and planning, neural suggestions, verification, [decision models](decision-models.md), [multi-agent organizations](multi-agent-organizations.md) and [iterated distillation/amplification](iterated-distillation-amplification.md). Never equate reward maximization with task correctness, permission or human benefit. Count unsuccessful training and evaluation, with cost per accepted task and amortization over workload; measured wall power deferred.

## Discovery sequence

1. Core value, policy, actor-critic and model-based methods, plus small-state sample-efficient learning.
2. Offline RL, logged-data support, off-policy evaluation and conservative improvement.
3. Hierarchical and recurrent policies, transfer, continual learning and model-based/symbolic composition.
4. Preference, process and verifiable-reward learning; compare supervised and preference-only baselines.
5. Multi-agent and multi-team coordination, separate credit assignment from actual team outcomes.
6. Track emerging architectures, benchmarks and negative results; expand axes as needed. Exact citations and paper-specific results go in the ledger, not this taxonomy alone.

## First local comparison

[X75](../runs/X75-dev-001/README.md) compares tabular Q-learning, SARSA and empirical-model planning, online and offline, with known-dynamics oracle and fixed policies. Under a matched transition budget in two tiny stationary MDPs, pooled empirical models approach oracle more quickly. This comparison favors the supplied stationary structure and uses only one offline Q pass; it is not evidence that model-based RL generally wins. Next isolate prior and replay budget, then broaden to other algorithm families.

[X76](../runs/X76-dev-001/README.md) isolates prior and replay: pooled dynamics won on stationary tasks but failed to improve as evidence accumulated under time-varying transitions; a supplied early/late phase model recovered much of the gap. Exact time-indexed empirical model and direct batch fitted Q agreed on 96 shared logs by equivalent Bellman backups, so architectural label alone explains no quality difference. Next study discovery of state abstraction and other RL categories on new workloads.

[X80](../runs/X80-dev-001/README.md) extends offline RL to contextual-bandit policy evaluation on prior X55 outputs. Under simulated biased logs DR reduces RMSE versus IPS, but the simple direct estimator wins in some conditions. 9,765/9,812 zero-support contexts for margin-50 make its value almost unidentified, so point estimates abstain. Preserve logging propensities and support; next test prospective exploration and partial-log reward fit on a fresh source.

[X81](../runs/X81-heldout-001/README.md) tests quota-limited adaptive and uniform contextual-bandit feedback on a new digits slice. Adaptive feedback improves immediate training reward yet ties the fixed margin rule in all four heldout conditions, even with full-feedback baseline. Retain negative result; use the simpler route and investigate new families rather than tune this test.

[X82](../runs/X82-dev-001/README.md) exercises multi-step on-policy REINFORCE and a learned Monte Carlo value baseline with exact arithmetic terminal rewards. Supervised exact-teacher imitation wins both mixes at beam8; exact scan wins overall in quality and measured posthoc runtime. Baseline benefit mixed, privileged teacher supervision and training costs differ, no A3C reproduction. Next compare reward shaping or checked decomposition under explicit total verification budget on a new family.

[X88](../runs/X88-dev-001/README.md) compares sparse Q, potential reward shaping, equivalent Q initialization and a naive progress bonus. Shaping/init improve early sample efficiency but match exactly; by 16,384 steps sparse Q wins on the detour map. Naive progress bonus collapses to 1.56%/6.25% true success despite more training. Independent DP confirms optimal action-set invariance for potential shaping, not naive reward. Use equivalent table initialization when assumptions hold; next test temporal abstraction or transfer.

[X89](../runs/X89-dev-001/README.md) compares individual, group and centralized terminal Q learners under global vs local credit and an optional one-bit message in each direction. Group-local improves early local-task success, but on cross-task group-global hits its 50% information ceiling while local credit remains around 25%. Communicating sufficient task information restores 100%; exact known rule simpler than learning. Not neural QMIX or long-horizon MARL. Next use sequential group tasks with partial observations, explicit message budgets and stale/dropped messages.
