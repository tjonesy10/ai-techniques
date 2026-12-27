# Swarm engineering: test agent-native environments, not just more agents

User-supplied primary practitioner essays by Brendan Hopper: [terminology, October 4, 2026](https://swarmengineering.org/vibe-coding-ai-engineering-disambiguation.html), [introduction, October 26, 2026](https://swarmengineering.org/introducing-swarm-engineering.html). These are practitioner proposals and self-reported operating experiences, not controlled experiments or independently validated superiority.

## Distinguish the axes

- **Autonomy:** how much work a human delegates (assistive through independently selected tasks).
- **Tool design:** interfaces and records designed around human engineers versus machine consumers. This is orthogonal to autonomy; a human-accountable system can use machine-native tools.
- **Coordination:** central assignment versus delegated, peer-discovered or competitive work. Beads-style durable task records, proof-of-work handoff (HOP), and a shared ledger are candidate mechanisms, not evidence that decentralized governance is superior.
- **Purpose:** platform improvements that make agents more capable versus products agents build. Our research evaluates bounded, user-chosen objectives, not uncontrolled self-directed activity.

The strongest useful proposition is that better representations, APIs and coordination protocols reduce the capability required to solve a task, even when model weights are frozen. Optimize for correct accepted outcomes per resource, not token throughput or worker count. A model's intuitive API call is a useful hypothesis for interface design, but deterministic validity, permissions, maintainability and tests must decide whether to implement it.

## Observations and limitations

Hopper describes an approximately 20-agent colony on its own hardware. The author reports availability below 80% over six months, including five days of downtime tied to interacting safeguards. Neither baseline, operational definition, independent audit nor error distribution is supplied. Treat these as reported failure experience, not evidence that agent-only review, autonomous recovery or a particular security design works better. Separate coordination latency from correctness and authority. Cryptographic signatures authenticate attestations; they do not establish factual correctness or confer user authorization. Multiple reviewing models may share blind spots. Keep secrets out of model inputs and enforce least privilege in deterministic tool services. Do not let agents change safety policy, spend, publish, control external systems, or approve themselves.

## Suggested controlled test (not executed)

Use a frozen synthetic repository maintenance task set and an independently generated test oracle, seeded with stale leases, ambiguous requirements, dependency edits, misleading passing partial tests, compromised reviewer messages and interruption. Reference existing [multi-agent organizations](multi-agent-organizations.md), [formal verification](formal-verification-agent-systems.md) and the lab's transactional world-state/recovery work.

1. Fixed model/call/time budget; identical initial artifacts; compare conventional issue+manager routing versus typed task record and deterministic lease routing; add peer task discovery only as a separate ablation. Use Dory and Inkling where feasible plus a no-model scheduler baseline.
2. Model-native task contracts encode dependencies, scope, input revision, output type, budget, failure and completion evidence. Each worker may propose but cannot certify its own work; deterministic independent tests and a distinct verifier decide release, solely in a local sandbox. Keep human approval unchanged for consequential external effects.
3. Compare compact and conventional interfaces at matched operations. Record full end-to-end costs, accepted completions, silent failures, duplicate and stale work, coordination messages, replay recovery and human intervention. Model-only reviewer agreement is not a success metric.
4. To test capability uplift, compare smaller model plus typed environment versus larger model plus conventional environment and equal-model control. Use unseen repositories and injected faults; record regressions and rejected work. If simple deterministic scheduling wins, retain it.

Follow-up source leads: [HOP protocol](https://hop.systems/) and author-linked Beads Rust fork (not independently inspected here). No external service enrollment, execution, signing or outbound communication authorized.

A single-agent control is now specified in [minimal coding-agent harness](minimal-coding-agent-harness.md), based on Huntley's workshop and pinned source inspection. Measure the value of scoped context, typed tools, escalation, durable state and independently checked outputs before adding coordination.
