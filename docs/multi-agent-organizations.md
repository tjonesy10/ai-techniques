# Multi-agent systems and multi-team organizations

Maintainer priority, 2026-12-24 CT. Linked questions Q02, Q04, Q05, Q07–Q12. Study not merely several prompts in a shared chat, but groups of agents with separate objectives, scoped state, different models, internal coordination and explicit inter-group communication. Include groups of groups and dynamic formation/dissolution; human authority remains separate.

## Architectures to compare

- Single capable agent; single agent plus tools; flat homogeneous parallel agents; heterogeneous specialists; hierarchical manager/worker teams; peer teams with negotiated contracts; isolated competing groups; federated or blackboard coordination; dynamic task-specific pools and nested team-of-teams.
- Proposed research organization: discovery group searches and extracts source-backed claims; architecture group proposes and critiques compositions; implementation group builds isolated branches; experiment group owns frozen trials; independent verification group scores artifacts blind to proposer; integrator reconciles signed evidence, checks dependencies and releases only verified work. Groups may run in parallel and have internal agents; one accountable owner per deliverable.
- Represent work as typed task/claim/evidence/receipt messages with provenance, dependency revision, idempotent handoff, explicit deadlines and budgets. Use durable shared state, partition writes by ownership, test stale leases and prove recovery. Avoid agent chatter treated as completed work.
- Compare topology, group heterogeneity and allocation, communication cost, shared-state synchronization, conflict resolution, evidence diversity, common-mode errors and escalation. Model consensus cannot substitute for correctness; verifier stays independent of candidate proposer. No unapproved external communications or execution.

## Initial alphaXiv screening queue

D-20261225-06; discovery only:
- [Scaling Up While Scaling Down: Enabling Coordination for Teams of Smaller Open-Weight Agents](https://arxiv.org/abs/2612.31619)
- [Organizational Principles Enable Collective Intelligence in Embodied AI](https://arxiv.org/abs/2609.11737)
- [More Agents, More Echo: Why LLM Multi-Agent Systems Overlook What Only One Agent Knows](https://arxiv.org/abs/2612.24280)
- [Emergent Communication Topologies from Local Reasoning Refinements in Multi-Agent Systems](https://arxiv.org/abs/2612.34994)
- [How does Adversarial Influence Scale in Multi-Agent Systems?](https://arxiv.org/abs/2609.30028)
- [Artificial collectives of specialists and generalists excel at different tasks](https://arxiv.org/abs/2606.20877)
- [An Empirical Study of Multi-Agent Collaboration for Automated Research](https://arxiv.org/abs/2603.29632)

## Candidate experiments (not executed)

1. Simulate identical multi-stage tasks with seeded dependency graphs and independently verifiable results. Compare centralized deterministic scheduler, one model, flat team and nested teams at same total calls/completion budget. Separate scheduling effects from extra compute and parallelism.
2. Give different groups unique necessary evidence and inject stale facts, wrong consensus, duplicated work, lost acknowledgements, stalled worker, compromised proposal and changed goal. Measure verified output, bad effects, missed unique evidence, duplicated work, messages/tokens, human interrupts, latency and restart recovery. Compare shared log vs partitioned stores and mandatory evidence receipts.
3. Test group-level allocation using decision models, adaptive looped specialists, non-autoregressive proposal generators and deterministic state/verification. Report per-stage ablations and full workflow results, including cases where single agent or simple scheduler wins.

Do not infer collective intelligence merely from agent count. No actual persistent agent fleet or unrestricted authority implied. Power measurement deferred.

## Agensh 1.5: refresh workers, keep the organization (2026-12-27)

[Primary five-page report](https://arxiv.org/abs/2612.26966v1), [code lead](https://github.com/microsoft/Agensh). Gitea + Mattermost + shared context; asynchronous claim/action/merge loop. Workers can retire after committing findings or explicit handoff; replacements inherit integrated team state, not predecessor prompt history. Cross-claim suggestions go through owners, who implement or give reasoned rejection. 16 agents × 6h vs one × 96h nominally matched agent-hours on five hardest ProgramBench tasks; author-reported token-dollar frontier usually favors 16 agents after early checkpoints, no exact coordinates inferred from figures. At same 16-agent six-hour schedule Claude Agensh 1.5 averaged 75.7% test pass at $2,140 per task vs 1.0 75.0% at $2,542 (15.8% lower indicated cost, +0.7 pp). GPT 6.1 Sol frontier improves from $200. On 20 hardest DeepSWE tasks, eight Claude agents × 1.5h, three seeds: 43.3% vs 33.3% pass rate for 1.0. Neither result establishes independently accepted completion or current billing.

**Limits:** Five hardest ProgramBench tasks, selected extreme case; equal nominal agent-hours (96), not equal realized tokens, model calls or actual cost. ProgramBench average test-pass rate is not fraction of fully completed or accepted tasks. No reported uncertainty or replicated ProgramBench seeds in text; DeepSWE three seeds, 20 hardest tasks, fixed wall-time with team size increasing total agent-hours. Version changes jointly lifecycle and suggestions; no isolated attribution. Claude multi-agent costs exceed $2,000 per task; not evidence small-team hobby economics, tiny-model transfer, or safety.

For this lab: test the two mechanisms separately with fixed total compute, authenticated ownership, versioned accepted artifacts, no auto-publication by untrusted suggestion, and independently scored end-to-end outcomes. A central owner of integrity and budget can coexist with decentralized task discovery.

## Agent-native swarm engineering

See [swarm engineering practitioner review](swarm-engineering-review.md) for an orthogonal comparison of tool audience, delegation and coordination. Test whether typed interfaces and shared evidence permit smaller models to achieve the same independently accepted outcome, not whether a larger uncontrolled swarm can spend more compute. The author's colony downtime illustrates why recovery, authorization and common-mode verification remain central evaluation criteria.
