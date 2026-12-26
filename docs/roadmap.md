# Experiment roadmap

The most useful first question is not which model resembles the brain most. It is which workload can be completed acceptably under a measured system budget, and what changes reduce compute, time, cost and energy without hiding work or lowering reliability. See [efficiency and cost-effectiveness](efficiency-cost.md), Q13 and Q14.

## Candidate portfolio

- **Evidence-first compound system (SYS-D):** [explicit interfaces and staged research proving ground](evidence-first-compound-architecture.md). This is a proposed composition of bounded findings, not a validated end-to-end architecture.

1. **Small model plus exact memory and checked actions**: start with cheap deterministic decisions and lossless event storage; use a model for ambiguity and a validated planner for actions. Test if exact recall and rules make a small model adequate.
2. **Dynamic specialist portfolio**: compare dense, recurrent/state-space, hybrid, sparse and low-bit models. Route by observed task quality and total resource/cost profile, not provider price alone. Include routing/retry costs and hardware support.
3. **Looped transformers / recurrent-depth models**: share parameters across repeated latent refinement, test fixed versus adaptive depth against parameter- and compute-matched untied models, and explore integration with deterministic verification and memory. See [looped transformers research track](looped-transformers.md).
4. **Decision-model hybrids**: fast explicit-choice scoring and learned policies select actions, tools, models, and deliberation budgets; independent state/evidence checks remain authoritative. See [decision models](decision-models.md).
5. **Non-autoregressive and hybrid generation**: masked/diffusion, parallel structured prediction, recurrent refinement and hybrid generation with matched quality, compute, time and memory. See [non-autoregressive AI](non-autoregressive-ai.md).
6. **Multi-team multi-agent organizations**: compare flat ensembles, hierarchical groups, peer teams, nested teams and dynamic partitions under matched budgets and independent verification. See [multi-agent organizations](multi-agent-organizations.md).
7. **Continually learning research agent**: separate candidate generation from evidence, verification and skill promotion. Maintain state through interruptions and review new rules on held-out cases before promotion.
8. **Neuralese recurrence and memory**: distinguish within-task latent reasoning from cross-segment recurrent working memory; require causal controls and exact external memory at authority boundaries. See [neuralese recurrence and memory](neuralese-recurrence-memory.md).
9. **Iterated distillation and amplification**: test bounded, independently verified decomposition and repeated imitation on held-out benign tasks. See [iterated distillation and amplification](iterated-distillation-amplification.md).
10. **Reinforcement learning families**: study classical, deep, model-based, offline, hierarchical, cooperative, preference/reward-model and hybrid methods across overlapping axes. See [reinforcement learning research map](reinforcement-learning.md).
11. **Embeddings and representation learning**: compare efficient text and multimodal encoders, hybrid retrieval, compression and index lifecycle under independent task, memory and cost checks. See [embeddings research track](embeddings.md).

12. **Sparse autoencoders and feature discovery**: reconstruct text model activations, test true latent factor recovery against random controls and evaluate compression, causal fidelity and cost. See [sparse autoencoders](sparse-autoencoders.md).
13. **Text-first world models**: compare executable symbolic, probabilistic belief, causal, neural latent, and language simulator approaches, including partial observability, action-conditioned transitions, counterfactuals and continual repair. See [world models](world-models.md).

14. **Bayesian deep learning and uncertainty:** calibrated predictive and belief-state models, uncertainty under shift, active clarification and Bayesian decision-making (Q15).
15. **Generative modeling and energy-based inference:** compare probabilistic/autoregressive/diffusion/flow/latent generation and joint compatibility energies for text/structured reasoning, planning and world models (Q16–Q17). See [probabilistic, generative and energy models](probabilistic-generative-energy-models.md).

16. **Hierarchical memory:** OS-style working context and paging, episodic and semantic graph/tree memory, neural continuum and procedural experience across multiple timescales (Q18). Test [hierarchical memory](hierarchical-memory.md) against flat retrieval, exact state and long context while counting maintenance, permission, and correction costs.

17. **Frozen-weight improvement:** prompt/context optimization, benign activation steering, inference-time search and constrained decoding, plus agentic workflow and verified skill evolution (Q19). See [frozen-weight adaptation](frozen-weight-adaptation.md).

18. **Inference RAM frontier:** compare verified text capability versus actual whole-inference peak memory for low-bit, hybrid recurrent attention, looped experts, offload and fast-weight memory (Q20). See [RAM frontier](inference-ram-frontier.md).

See [evidence-led text memory stack](evidence-led-memory-stack.md) for the current integration direction and experiment-linked boundary contracts. These systems are hypotheses, not implementation or benchmark claims. One cross-track candidate: an exact world-state and permissions layer, a decision model selecting specialist and effort, looped or non-autoregressive models proposing solutions, group-level coordinators handing off evidence, and a separate verifier authorizing only valid current-state outputs. Compare this full composition against simpler variants; components must earn their place.

## Run order

- X01: establish instrumented energy baseline and route policies. Start with local CPU or available accelerator and a wall meter.
- X02: exact memory and symbolic rules, with deliberate contradictions and stale information.
- X03: independent verification of creative search and known-invalid candidates.
- X04: durable work and safe handoffs under injected failure and restarts.
- X05: compare neural architecture alternatives on matching local budgets, including looped transformers, adaptive recurrent depth, decision models, non-autoregressive approaches, and neuralese recurrence/working memory. Defer expensive training and unsupported hardware.
- X06: search compositions subject to energy, time, working memory, data and quality constraints; static smallest-adequate baseline must be competitive. Include multi-group agent topology, coordination and integration ablations, bounded distillation/amplification and reinforcement learning policy alternatives.

Freeze task suites and held-out examples before measuring. Use same-model controls where possible and blind independent acceptance. Report per-task outcomes, failure modes, human review time, cost and all failed runs. Do not claim general intelligence from a narrow success.

## Initial gaps

No source in the seed establishes a general-purpose system operating at 20 W wall power. No evidence establishes perfect retrieval or general creativity. Hardware-specific and estimated results require direct tests. Trust, privacy, authorization, multi-agent coordination, pretraining/distillation, retrieval security, calibration and longer-term real-work evaluation need deeper targeted research. No leaderboard until comparable runs exist.

While power measurement is deferred, report accepted tasks, compute/time/memory where measured, cost boundary and comparison to the simplest deterministic or fixed-model baseline. Add measured wall power and joules per accepted task only after the maintainer reopens X01. A cheaper approach winning is a valuable finding.

## Laboratory development milestones (proposed)

The long-term vision is an autonomous research laboratory, not just a paper collection. Treat the following as dependency-gated stages, not calendar commitments.

1. **Foundation (roughly first month):** repeatable alphaXiv intake and validation, evidence graph derived from linked records, frozen cognitive fixtures, independent judge, and instrumented local baseline. Gate: another agent can reproduce source extraction and baseline measurements, and the judge catches deliberately invalid submissions.
2. **Modular runtime (roughly second month):** small interchangeable interfaces for model, exact memory, symbolic state, planning, search, deterministic tools, verifier, routing and durable execution. Compare individual and combined components. Gate: a bounded experiment shows a verified improvement or a useful negative finding under matched conditions.
3. **Architecture discovery (roughly third month):** budgeted search over compositions, independent review of hypotheses, versioned protocols, comparable measurements and repeatable promotion of improvements. Gate: a candidate not selected in advance beats a credible baseline on frozen tasks and can be reproduced by another contributor, or the laboratory explains why no candidate wins.
4. **Expand carefully:** increasingly realistic tasks and longer horizons, transfer to unfamiliar domains, independent replications and materially broader resources only when warranted. Measure progress toward 20 W under the same workload/quality boundary rather than claim success from a toy test.

See [status](status.md) for the currently actionable critical path and [experiment protocol](experiment-protocol.md) for gates. The timeline is an aspiration; prerequisite measurements, access, budgets and correctness determine when to progress.

## Maintainer decision: defer power measurements (2026-12-24)

Continue non-energy capability experiments, beginning with X07 memory development fixtures and then X02. Defer X01 wall-power measurement and energy-specific gates in X05/X06 until the maintainer resumes them. The 20 W objective and measurement boundary are unchanged; no estimated or proxy quantity may be described as measured wall power. Use verifiable task quality, errors, completion, elapsed time or memory where actually measured. Report energy as unknown. The deferred meter is not an active blocker for other research.
