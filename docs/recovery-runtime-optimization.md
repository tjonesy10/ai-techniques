# Recovery, runtime optimization and certified learning

Primary-paper reviews, 2026-12-27. All results below are author-reported, not locally reproduced. These are complementary research directions, not a claim that composing them improves a system.

## Permission to Retry: A Study of Authorization and Recovery in AI Agent Workflows

[Primary source](https://arxiv.org/abs/2610.31916v1), Sections 3–7; Tables I–III.

Retained-ledger reconciliation under changing authority. Per host, retained-ledger reconciliation passed 42/42 (21 checked completions, 15 denials, 6 unresolved); cached retry passed 30, revalidate 36, stable-key 31. All 168 paired host cells agreed.

**Boundary:** One synthetic action, authored controls and provider/checker from same project; not framework defaults, no deployment, public executable repository unavailable. No in-transaction crash, real IAM races or concurrent workers. Strict repeat-freshness contract; no instant remote revocation.

**Cost:** Fixture wall timings include startup and different retry wait; not a fair host speed ranking.

**Next experiment:** Add native mock-provider crash/revocation corpus with read and write authority separate, independent effect ledger; test unknown as explicit outcome.

## AnchorOpt: Structured Runtime Optimization in Agent Harnesses

[Primary source](https://arxiv.org/abs/2612.25069v1), Tables 2–3; Sections 4.3–5.

Boundary-conditioned residual-driven controller search. BFCL strict test success: Gemma 4 12B 19.0→30.0% (five matched runs); Granite 4.2-8B 19.0→28.6%; Qwen host retained. In AppWorld Qwen baseline retained. More frequent intervention removed 326 length violations but introduced 409 redundant calls vs 188 and 23 for one activation per branch.

**Boundary:** Empirical promotion not a proof of safety; fixed loop and finite adapter actions, sequential search may miss interactions; several results single runs and different native configurations; transfer may fail. No direct tiny model evidence.

**Cost:** Offline optimizer can be stronger than deployed model; added interventions may cost tokens and tool calls.

**Next experiment:** Use typed pure local controllers, freeze acceptance and explicit cost, compare exact rules with learned candidates and independently score untouched transfer.

## EvoX: Rethinking the Agent Harness as a Runtime Policy

[Primary source](https://arxiv.org/abs/2611.15006v1), Sections 3–6; Figure 4; Table 1.

Separate semantic and operational policy with matched harness evaluation. EvoX numerical success 56.2%, Pi 55.9%, Claude Code 55.3%, Hermes 54.4%, Prime 50.4%, Codex 49.6%; +3.0 points vs mean of others, heterogeneous by model; memory/evolution/extensions disabled.

**Boundary:** Common scored subset; not all planned pairs. Native harness differences intentionally not held fixed. Results are source-reported, numeric ranks not proof of statistical superiority. Frontier hosts, not small local models; no memory/evolution evidence in benchmark.

**Cost:** Record per-task tokens/CPU/wall and failures; no measured cost claim imported.

**Next experiment:** Compare baseline minimal harness and typed runtime using paired model/task IDs with shared budget and independent outcome verifier; missing executions stay visible.

## Provably Unforgettable RL: Formal Guarantees for Mitigating Catastrophic Forgetting in Continual Reinforcement Learning

[Primary source](https://arxiv.org/abs/2612.39528v1), Equations 11–13; Tables 2–4; Figure 2.

Certify retained policy-return bounds using intersecting parameter regions. Average forgetting 0.000 on FrozenLake/MountainCar/Acrobot and 0.001 CartPole. Average performance FrozenLake 0.729 vs LwF 0.900, Acrobot 0.610 vs 0.705; MountainCar 0.878 vs 0.865, CartPole 0.954 vs 0.952. Known MDP guarantee deterministic, unknown MDP confidence conditional.

**Boundary:** Finite discretized MDPs, one-hot task identifiers, greedy policies, sound relaxation and confidence set assumptions. Preservation of lower bounds not perfect memory, not general language learning; restricted regions may hurt plasticity. Code linked by paper, not executed.

**Cost:** One million environment steps per control task; additional certification transitions and verification compute.

**Next experiment:** Evaluate certified bounded update of small symbolic policy with drift, explicitly separate unknown dynamics confidence from exact policy invariants.

## Synthesis

The strongest immediate target is a small Rust execution kernel with typed recovery semantics, Lean proof of pure transition invariants and explicit runtime contracts for external effects. Keep a model’s semantic proposals distinct from operational authority. The two different native hosts in Permission to Retry produced identical outcomes under matched application rules: switching languages or platforms alone is not the source of reliability. AnchorOpt suggests learning small controllers offline, but admission should be separate from empirical improvement. PURL suggests a different, longer-term route for preserving prior skills under training: certify measurable lower bounds, account for uncertainty and report plasticity losses.

For X400, port the X399 budget ledger and compare independently against frozen traces; do not describe that as a formal proof of Rust. Afterward, extend provider recovery to acknowledge-loss, delayed commit, expired deduplication, revocation and independent read permission. Include unknown outcomes in resource accounting, not as completed work.
