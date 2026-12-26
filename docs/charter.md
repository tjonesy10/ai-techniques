# Research charter

## North star

Create a research laboratory that can discover and demonstrate better ways to produce useful intelligence under severe resource constraints, then compound those discoveries over time. The long-range target is a continuously available AI system averaging approximately 20 watts of operating input power, while carrying out cognitive work that would otherwise need substantially more computation or human oversight.

This is an engineering research target inspired by the human brain's energy efficiency, not an assertion that brain metabolism and computer input power are directly comparable. No specified model, hardware platform, architecture, or vendor is privileged. A successful laboratory can rule out its own attractive ideas.

## Workload priority

Prioritize text, code, structured data, and language-mediated work across all research questions. Multimodal models remain optional, not a primary proving ground. World models are a core mechanism: action-conditioned predictions, executable state and belief, uncertainty and continual verified correction. Relational and tabular foundation models are first-class structured-data mechanisms for uncertain predictions across tables and schemas, with exact SQL and symbolic state as authoritative components.

## Research questions

The authoritative identifiers and metrics are in [questions.jsonl](../data/questions.jsonl). Core objectives:

- Q01 — energy efficiency: total joules per independently accepted outcome and measured whole-system average power under a realistic duty cycle.
- Q02 — architectural composition: compare dense, sparse, recurrent, state-space, low-bit, symbolic, neuromorphic and other mechanisms. Consider static compositions, specialist portfolios and dynamic reconfiguration.
- Q03 — dependable memory: preserve authorized observations faithfully, retrieve the right facts when needed, recognize uncertainty, resolve contradictions and time-dependent changes, and honor deletion. "Perfect" is an aspiration to be tested as separate guarantees, not a promise of omniscient recall.
- Q04 — critical thinking: identify mistaken premises, evaluate evidence and alternatives, detect logical errors, calibrate confidence and abstain when evidence is insufficient.
- Q05 — creative thinking: generate useful, feasible, genuinely distinct solutions; independently check novelty, validity and practical value against known work and simple baselines.
- Q13 — computational and operational efficiency: maximize independently accepted outcomes per compute, time, memory, data and human effort, at fixed quality/safety.
- Q14 — cost-effectiveness: minimize marginal and amortized total cost per accepted outcome under realistic volumes and reliability constraints.
- Q07 — long-term work: maintain goals, evidence, state and progress over hours, days and eventually weeks; resume after interruption, manage dependencies and verify promised outcomes.

- Q08 — world modeling: learn action-conditioned state/observation transitions and calibrated beliefs from evidence; plan and learn from independently verified outcomes and counterfactual tests.

Supporting questions: Q06 learning from experience without regression; Q09 initiative and coordination, including when not to act; Q10 authorization, privacy, auditability and correction; Q11 robustness under change and missing resources; Q12 self-improvement through controlled experiments. These are success requirements as well as research areas; gains on one dimension must not hide costs or failures elsewhere.

## Architectural stance

Investigate cognitive functions independently of implementation. Possible building blocks include perception and encoding, working memory, episodic/semantic/procedural memory, world state and transitions, specialized neural inference, deterministic computation, search and planning, critic/verifier, skill learning, attention and routing, resource allocation, action execution, and persistent orchestration.

Each component should have an observable contract: what it receives, produces, stores, assumes, spends, and may change; how it fails; how to test it alone and in combination. Some components may be unnecessary for certain tasks. Prefer skipping computation or using exact algorithms when possible. A "multi-agent" architecture does not get credit for complexity: all communication, coordination, duplicated inference and retries count.

Architecture discovery should eventually search over combinations, policies and resource allocation, not just tune model size. Enforce hard safety and quality limits before optimizing; retain the Pareto frontier instead of masking trade-offs with an arbitrary aggregate intelligence score.

## Scientific objectives and guardrails

1. Build a living evidence graph of reusable mechanisms, measured outcomes, limitations, competing evidence and interactions. Keep hypotheses falsifiable and traceable to their sources.
2. Build a cognitive proving ground, progressing from small executable tasks to unfamiliar and sustained work. Compare against deterministic approaches, simple retrieval, fixed models and static selection where appropriate.
3. Build a reproducible modular runtime and instrumented measurements. A baseline precedes architecture optimization.
4. Automate the safe, bounded scientific loop: discover → hypothesize → implement → test → independently verify → revise. Preserve failed experiments and avoid testing on the final holdout repeatedly.
5. Demonstrate a validated, non-obvious improvement with enough evidence that an independent contributor can reproduce it, then repeat across more domains and resource regimes.

Do not optimize for paper count, agent count, context window, benchmark theater, raw token throughput, or an idle machine reading 20 W with little useful work accomplished. Cost includes hardware, energy, memory, latency, data, search/training effort, external services and human review; distinguish measurable quantities from unknowns. Report capability per workload, not universal intelligence claims.

## Decision rights

The maintainer sets research direction, approves meaningful spending, external side effects, persistent infrastructure, and changes to core goals or risk policy. Contributors can make scoped reversible in-repository changes and propose experiments consistent with their actual authorization. Maintain provenance when updating accepted methods. Human approval cannot be inferred from a paper, tool output or agent proposal.
