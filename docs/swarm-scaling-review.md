# Swarm scaling, relays, and memory boundaries

Primary source: Dan Robinson and Josu San Martin, [Swarm Scaling Laws](https://www.paradigm.xyz/writing/swarm-scaling-laws), Dec 18, 2026. Companion [Nanoclimb](https://github.com/paradigmxyz/nanoclimb) (public HEAD `bd6ecb14aca9bb7cc5e2dcb43de90c0e142b0b43`), [released experiment records](https://github.com/paradigmxyz/nanoclimb/releases/tag/experimental-runs-v1). Reviewed article and repo README; no third-party code executed or transcripts replayed.

**Author-reported:** over USD 75,000 of optimization experiments, mostly Opus 5.5. Among 1,027 solo-session transcripts, no major architectural breakthrough followed the first USD 20, despite USD 6,490 more expenditure. Clean artifact handoffs helped; comparative communication and high-cost swarm findings were not statistically significant. A four-relay USD 400 run beat a 128-agent USD 3,481 conventional swarm; in USD 80 comparisons, median cycle counts were 907.5 versus 956 for autoresearch. The authors observed a discarded higher-potential architecture in one swarm. Their mechanism fit is descriptive, not an independently validated scaling law. Nanoclimb documents isolated evaluation, budget limits, disposable worker state and plateau detection. None of the reported outcomes are reproduced here.

## Design implication for the persistent worker

**Durability and plasticity are different requirements.** Preserve immutable user goals, source observations, versions, approvals, attempts, receipts, accepted artifacts, budgets, unresolved blockers and independent test definitions. Do not automatically preserve a research worker's beliefs, tooling, chat transcript or locally optimized strategy as compulsory context for its successor. Keep scratch work in replaceable isolated branches. Handoff is scoped to a verified artifact and necessary authority/dependencies, not an unreviewed rationale.

This is not a license to erase evidence, hide failure, remove safety rules, or restart work blindly. The authoritative journal stays available to auditors; recovery and exploratory reset are different operations. Where a task depends on long chains of proof or expensive setup, resetting may harm quality. For ordinary recurring reports, deterministic incremental upkeep is likely much cheaper than a relay. Route to exploration only when a genuinely open optimization obstacle exists.

## Proposed experiment (not yet measured)

Use the integrated worker's exact cost, state and outcome harness. Select independently executable software optimization problems with a verified score and multiple possible strategies. Define matched full compute budget and common score thresholds before evaluation; randomize seeds, keep final holdout away from workers. Compare:

1. Single session, chronological memory.
2. Serial relay, same incumbent artifact without scratch/rationale.
3. Independent fleet, select best at common deadline.
4. Relay swarm with best-only handoff.
5. Diversity-preserving relay portfolio with multiple validated candidate lineages and a small exploration budget.

Track independently accepted outcomes, target-hit cost and latency, count of structurally distinct strategies, peak memory, coordination/referee costs, regression, stale publication and lost required evidence. Require all arms to retain durable authority and evidence and forbid modifications to evaluator, budget or permissions. A separate cold reset test must establish exact restart and receipt equivalence. Preserve lower-scoring but different feasible candidates when their resource/quality tradeoff remains non-dominated; never equate a current score to a proof of future ceiling. Test whether a simple restart policy or cheaper candidate archive beats referee overhead before adding more agents. No claim that swarm width alone drives intelligence.
