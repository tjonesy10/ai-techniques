# Text-first world models

World models are now a first-class research priority (maintainer request 2026-12-26 UTC). For this lab a world model is a **testable, action-conditioned model of a changing situation**, not a knowledge graph, an embedding, a transcript, or a fluent prediction by itself. The target is an agent that learns how a textual, code or tool-mediated environment works, predicts consequences of possible actions, detects gaps, plans safely, and improves its model as it observes outcomes. Vision/audio/video are optional follow-ups.

## What must be modeled?

Separate seven contracts:
- **Observations**: append-only source record (document, tool result, message, transaction receipt, time and provenance). Input is incomplete and can be erroneous.
- **State and belief**: typed symbolic variables, relations and revisions or latent state distribution. Unknown, conflicting, absent, and false are distinct. Keep alternatives for partial observability rather than defaulting unknown to false.
- **Transition**: given a state and action, predict next state or a distribution of possible state changes (including failure, no-op, exogenous event). Precondition/effect model should identify when action is valid. Distinguish environment semantics from how they are phrased.
- **Observation model**: given a hypothesized state/action, predict what evidence would be visible, not arbitrary hidden state. Use new observations to update beliefs and test hypotheses.
- **Value/objective**: current user goal, preferences, constraints, uncertainty, cost, expected utility and opportunity cost. Distinguish objective/estimated reward from permission.
- **Planning**: counterfactuals, search, policy, simulation depth, risk/uncertainty, information-gathering actions and stop conditions. Keep proposed paths distinct from executed paths.
- **Learning/verification**: compare predicted with observed transitions; retain timestamped residuals, candidate rule changes, counterexamples and regression tests. Independent checker verifies actual results and authorization. A prediction is never a receipt of an actual external action.

A model can operate over typed object state, a neural latent, or both. Ideally a learned parser identifies candidate facts/actions from text, exact state/belief machinery tracks stable invariants, a learned residual predictor handles unknown dynamics, and a planner selects cheap actions. A verifier checks actual effects against source records. This is an architecture hypothesis, not a requirement to use every component.

## Families to compare

| Family | Representation and update | What to investigate |
|---|---|---|
| Symbolic | Logic rules, PDDL/STRIPS, state machines, code, planners, knowledge graph plus executable constraints | Rule induction from observed transitions, preconditions/effects, invariants, schema evolution, program synthesis, local repair and exact replay. |
| Probabilistic and POMDP | Belief distribution over hidden state, transition and observation likelihood, Bayesian filtering | Learn hidden states from observable traces; information-gain actions, uncertainty calibration, prediction of multiple possible outcomes, drift. Compare exact finite filter and particles. |
| Causal | Structural equations and interventions, causal graphs with uncertainty | Discover competing causal directions under interventions, confounding, counterfactual validity, invariant mechanisms across shifts; prediction does not prove causation. |
| Neural/latent | recurrent or state-space dynamics, transformer state tokens, JEPA-style prediction in representation space, model-based RL (e.g. MuZero/Dreamer; candidates) | Future state and outcome rather than surface text, long-horizon consistency, latent sufficiency, uncertainty, planning error, action conditioning. Focus on text/structured tasks. |
| Language simulation | LM predicts next observation from history/actions; retrieved or fine-tuned dynamics; multi-step prediction | Prompt baseline vs RAG past transitions vs parametric adaptation, process supervision, compact deltas rather than re-rendering entire history, error accumulation. |
| Neuro-symbolic/composed | Learned observation-to-state abstraction, explicit state and transitions, neural residuals or uncertainty, learned state refinement and exact verifier | Compare component ablations, fallback for unknown rule, drift-aware corrections, multi-agent shared belief and versioned local worlds. |
| Meta-world model | Model of task, tool, collaborator, model capability, cost and reliability | Learn which strategies work from actual receipts; predict cost/benefit of search, delegation and information gathering; do not let model certify itself. |

## Reviewed primary sources and implications

AlphaXiv selected PDF sections, pinned versions. All reported outcomes belong to authors; no local reproduction yet of these specific algorithms.

- [WorldCoder](https://arxiv.org/abs/2402.12275) is already in the lab. Existing X07–X17 exact memory/checked-action and X75–76 transition estimation are foundations, not proof of learning general world models from text. [PlanBench X39/40](../runs/X39-heldout-001/README.md) executes supplied action schemas; distinguish supplied rules from learned ones.
- [PatchWorld v7](https://arxiv.org/abs/2605.30880v7), abstract, §4: executable Python belief programs induced from offline observation/action traces, contrastive productive/blocked transitions, parser-gated synthesis and counterexample repair with disjoint train/repair/select/test. Frozen predictor uses no LLM calls. Reports .795 held-out macro token F1 across ten interfaces; surface fidelity and useful control diverge. CPU-friendly candidate; parser and repair costs remain real, no claim of model validity on unseen actions.
- [Learning POMDP World Models from Observations with Language-Model Priors v2](https://arxiv.org/abs/2605.13740v2), abstract, §§2–3: Pinductor generates executable hidden-state/transition/observation/reward programs, scores using filtered observation likelihood and repairs code from trajectories without privileged hidden-state labels. Authors report comparable reward/sample efficiency to privileged-state LLM baseline and competitiveness against deep RL with up to 330× more episodes in nine benchmark settings. Depends on compact specified state/interface and LLM prior; interaction count is not total cost. Relevant to hidden project/goal state.
- [Long-Horizon Textual World Modeling through Structured Reasoning v1](https://arxiv.org/abs/2610.06637v1), abstract, §§1–3: jointly supervised sparse textual state changes and future action sequence, compare one-step recursive vs direct multistep and raw-history baselines. Horizon 10: relative 12.3% gain ScienceWorld, 9.3% CEO-Bench, nearly 30% error reduction Jericho; counterfactual sensitivity study. Endpoint-only fidelity can hide errors; expose intermediate state and check each transition. Textual state is not necessarily true latent state.
- [How To Train Your World Model v1](https://arxiv.org/abs/2610.02542v1), abstract, §2.1: fine-tuning vs retrieval over experiences and simple prompt baseline. Fine-tuned model rewards higher on 15/20 settings; RAG sometimes wins and more data-efficient, naive prompting sometimes competitive. Hybrid core dynamics plus actively maintained hierarchical experience index; retrieve relevant transitions, not just similar descriptions. No implication that paid training or API is needed.
- [Qwen-AgentWorld v1](https://arxiv.org/abs/2606.24597v1), abstract, §1: 35B-A3B and 397B-A17B language simulator across seven environment domains, >10M trajectories, continued pretraining→SFT→RL; separate simulator vs unified decision/world model training. Strong source-reported benchmark results, model sizes and training beyond this lab. Useful as an architectural reference, not an executable default.
- [Neurosymbolic Action Model Learning under Partial Observability v1](https://arxiv.org/abs/2609.25766v1), abstract, §3: structured variational action-conditioned HMM combining hidden symbolic states, probabilistic action model, perception/emission and final supervision in six visual domains. Study the probabilistic symbolic model, not image processing; text-only analogue is needed.

The maintainer previously shared [NeoCognition’s symbolic world model writeup](https://neocognition.io/blog/continual-learning-is-world-modeling). Its useful design is an environment map, local rules and executable skills learned from feedback, external to weights. The article reports strong cost/quality gains, but its illustrated expert evaluation window extends into March 2027, after this review date, and the exact benchmark artifacts, timing and cost boundaries have not been independently audited. Treat the claims as unverified. For text/API-oriented follow-up, review [AutomationBench](https://arxiv.org/abs/2604.18934v1) (end-state scoring needs transition audits) and [ServeLearnBench](https://arxiv.org/abs/2610.07792v1) (evolving hidden policies, adaptation/regression; benign retail simulation only).

Further discovery candidates recorded in ledger. Review causal interventions and learned abstractions before experimenting; no need to reproduce visual world generators for this text-focused mission.

## Work to build

### X101 (completed): learn an executable text-workflow simulator from observations

[Results](../runs/X101-dev-001/README.md): narrow five-bit textual workflow. Stable symbolic 273/288 correct and zero invalid; exact table 204/288. After drift stale symbolic attempted 102 invalid releases. Refit all compatible hypotheses 240/288, zero invalid; nearest-edit prior 224/288, 59 invalid. Registered gate failed. Preserve uncertainty and actively acquire discriminating evidence before restoring authorization. The broader original design below remains an ambition; X101 tested only supplied conjunction grammar and one announced revision, not arbitrary text or extensive agent environments.


Create a benign local simulated document/task workflow with a hidden engine. World includes objects, dependencies, resource quota, partial visibility, mutable rules and asynchronous events. Text observations describe subsets of state, including blocked operations and revisions. Actions are typed, inert simulation only. Hidden ground-truth state is held back from training; independent engine uses it for evaluation. Start with a small finite state and a grammar controlled by seed. Ensure multiple possible histories share the same latest observation but require different actions.

Freeze training/repair/select/test trajectories, independent seeds and templates, and unobserved combinations, with deliberate observation paraphrases and contradictory reports. Compare:
1. directly choose action from latest text and history retrieval (cheap baseline);
2. memorize observed state/action→observation transitions (lookup);
3. learned finite empirical transition with exact belief filtering;
4. restricted executable rule induction from contrasting success and blocked examples, explicit preconditions and postconditions;
5. hybrid symbolic rule + learned uncertain residual/exception, refuse unsupported predictions and gather information;
6. privileged true dynamics oracle (ceiling; never pass hidden state to training).

Use the same offline transition budget and compare online simulated planning in fresh worlds. Check one-step **and** horizon 2/4/8/16 state/action prediction, action validity, unseen counterfactual pairs, hidden-state calibration/coverage, exact goal satisfaction and wrong accepted actions. Report simulation savings and errors, end-to-end latency, training/indexing/model updates, memory and compute. Surface text similarity is diagnostic only. Independent true-engine oracle verifies every transition and plan; intentionally corrupt states/rules/receipts to test detection. Learn across sequential regime changes with frozen earlier holdout, track adaptation lag, false change alerts, regression and recovery after restart. Freeze precise budgets, seeds and metrics in a contemporaneous preregistration before collecting outcomes. This is first a controlled authored task, not a broad held-out agent test or a source replication.

### X102 (completed): active diagnostics after rule changes

[Results](../runs/X102-dev-001/README.md): 64 fresh worlds, four drift modes. Four balanced queries 992/1,024 correct versus uniform 871, zero invalid; soft prior for choosing queries, but not pruning rules, 1,008/1,024 at four, as good as eight balanced. Hard nearest-edit pruning causes 45 invalid attempts at four. Prefer safe information-gain diagnostics and keep competing hypotheses; next test misspecified rule families and noisy/contradictory observations.

### Follow-up experiments

- External text environments: [ScienceWorld](https://github.com/allenai/ScienceWorld), [TextWorld](https://github.com/microsoft/TextWorld), [ALFWorld](https://github.com/alfworld/alfworld) and [Jericho](https://github.com/microsoft/jericho) are candidates. Review terms, benign task slices, simulator releases and artifacts before running. Prefer a small accessible environment with verifiable state; no third-party tool actions or arbitrary code execution. Measure transfer to held-out maps/workflows and observation wording.
- Separate causal discovery from correlations: create known simulated causal DAGs with observed confounders/hidden alternate causes; compare passive learning, intervention chosen for information gain and exact oracle. Check counterfactual decisions and abstention when observationally indistinguishable. No causal conclusions about real individuals.
- Evaluate action-conditioned neural representation: learn compact dynamics from local text/typed events, compare next-observation prediction, predictive latent/JEPA-style target and state-delta decoding, recursive versus direct multi-horizon models; baseline exact dynamics when known, separate value and text-loss. Hold out new combinations; require useful action decisions, not just low reconstruction error.
- Long-term work: model actual project-state transitions, dependencies, test outcomes and external receipts; shadow mode, read-only evidence, no write access for learned simulator. Use prediction to anticipate blockers, choose tests, schedule verification or ask clarification. Versioned world model and event log can be persisted and replayed after interruption. Explicitly test model repair, two collaborating agents with different observations, and conflicting evidence.
- Combine with [embeddings](embeddings.md), [sparse autoencoders](sparse-autoencoders.md), [RL](reinforcement-learning.md), [decision models](decision-models.md) and exact memory. Embeddings locate past transitions, SAEs may propose latent factors, RL learns policy or model, decision models choose a simulation budget. None grants authority; evaluate each contribution by ablating it.

## Executable contract and maintenance

Define immutable observed events, typed belief records with confidence/provenance, versioned transition hypotheses with explicit applicability, predicted outcomes and falsification tests. Retain competing hypotheses and unknown state rather than silently completing unobserved fields. Every committed model update has a counterexample and replays prior valid transitions; update only after regression and authorization checks. Store observations separately from learned model; a stale cache can be invalidated, and a conflicting claim can be retracted without rewriting history.

At action selection time, compare candidate futures under the current model revision and budget, identify facts that would change the decision, and request/perform safe information acquisition. The external effect boundary requires checked current state and permissions; hypothetical success is not evidence of actual success. After an authorized action the real receipt is the observation, the prediction is scored, and any model mismatch becomes a bounded repair task. Track independence of verifier, model and true environment. Only compare accepted outcomes per measured compute, storage, time and human effort; no watts inferred.

### X105 (completed): noisy and misspecified rule families

[Results](../runs/X105-dev-001/README.md): unannounced drift from AND to changed conjunction/OR/XOR, noisy read-only evidence. Expanded verified 878/1,024 correct versus narrow verified 740; zero invalid and only 305 exact checks, but 146 valid releases missed and 90% gate failed. Cumulative stale evidence worse than latest window after drift. Check-all if exact checks cheap; next compare active diagnosis and repeated probes on fresh cases.

### X186 (completed): continual online belief and active diagnosis

[Results](../runs/X186-dev-001/README.md): 32 fresh authored worlds with potentially recurrent, unannounced rule changes and noisy hypothetical probes, 3,072 decisions per policy. Hazard-passive 97.88% vs cumulative 83.95%, checks 44.69% of check-all, zero invalid via exact simulated authority. Decision-risk 97.53% with 42.68% checks, but misses comparative improvement and costs 3.3× passive local compute. Check-all wins accuracy and cheap simulated computation. 448 exact-roundtrip policy checkpoint receipts and 21,504 decisions audited; six corruption controls, byte-identical repeat. Next no-diagnostic and value-gated probes to avoid redundant observation before costly exact checks.

### X187 (completed): budgeted observation

[Results](../runs/X187-dev-001/README.md): 64 fresh worlds; value+sentinel reduces noisy probes by 66.7% at 96.65% vs full passive 97.71%, fails registered .5pp noninferiority. Value-only 96.58%, no probe 94.42%. Missed valid releases increase especially just after drift; all actual releases independently authorized. Real verification prices unknown. Explicit family expansion and change-aware information value remain open.

### X188 (completed): adaptive hypothesis-family expansion

[Results](../runs/X188-dev-001/README.md): 64 new eight-regime worlds; 327 to 561 explicit hypotheses. Surprise-triggered expansion reaches 96.73% overall with 64.4% of expanded hypothesis evaluations, but +0.36pp vs narrow in target regimes misses +2pp. Fixed expanded 97.36%, scheduled 97.48%, check-all 100%. Feedback selection hides systematic missed valid releases from exact surprise detector. Count exploration costs and validate external tasks next.

### Dense, language-centric causal state rollouts

[Cai et al., Strongly Language-Centric Causal World Models v1](https://arxiv.org/abs/2612.41447v1), [project](https://primecai.github.io/lcwm/), §§3–5, Tables 1–4. Text trunk autoregressively writes a detailed scene state before each short render chunk, then a flow-matching visual expert generates residual visual detail. The two share attention over interleaved action, prior state and render history; separate parameters, jointly trained next-token and flow losses. State descriptions generated at up to ~190 tokens per 0.2s chunk (5 updates/s), not a compact typed database. All earlier contexts retained, no external memory. Actions supplied, not selected by a policy. Annotation from adjacent ground-truth frames; rollout sees generated history.

In Minecraft 12.8s windows at zero history noise, jointly trained dense states 86% end-valid bot/70% human vs joint initial-state-only 82%/53%, frozen dense 54%/32%. At low noise 91%/69%. On 45 judge-filtered semantic revisit events, dense joint 66% vs joint initial-only 58% and frozen dense 31%. On 41 intervention/control windows, 83% make the requested change, 70% keep it on return, conditional retention 84%; joint initial-only 76%/48%/63%, frozen dense 57%/15%/26%. Counterfactual idle twin distinguishes action-associated vs spontaneous change; VLM judge, short traces and Minecraft-only constrain significance. The model's coherent description is not independently verified truth. No task-general memory, text-only transfer, resource-efficiency or perfect retention result.

Text-first adaptation: versioned state-delta journal plus periodic grounded snapshots, action/idle paired tests, replay after unrelated context or state revision. Compare full natural-language state rewrite each action, compact typed deltas plus exact archival baseline, and frozen snapshot-conditioned model. Score exact changed/unchanged facts, causal attribution, late revisits, false changes, tokens/CPU per accepted transition, and drift over long horizons. State must bind to independently verifiable observations or explicitly mark prediction. Do not equate a causal autoregressive mask with causal identification or reliable counterfactuals.
