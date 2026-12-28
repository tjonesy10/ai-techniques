# OpenFactory: an adoption candidate and conformance baseline

Reviewed 2026-12-28 UTC, maintainer-supplied. [Pinned OpenFactory 1.22.0 source](https://github.com/AgentlyLabs/OpenFactory/tree/4bee32e19295a50c182a924d5b2e9419e9fc2b69), MIT-declared, dependency-free Node CLI (Node >=18). README, specification, measurements, run documentation and selected runner source inspected read-only. No installation, account connection, paid calls or local execution.

## Where it fits

OpenFactory provides project-level factory definitions, a terminal dashboard, worker selection across coding agents, Git worktrees, handoffs and reviews. Its [specification](https://github.com/AgentlyLabs/OpenFactory/blob/4bee32e19295a50c182a924d5b2e9419e9fc2b69/SPEC.md) distinguishes nine audit requirements covering work discovery, tools, engineering rules, setup, checks, review and shipping. Recorded team assertions may close missing/unknown rows; they cannot override an observed problem. This is process conformance, not proof that a change works. Claude Code and Codex are the tested first-class workers; other CLI guides are not equivalent to tested subscriptions. Subscription use must comply with each provider's terms and available quota.

The [runner](https://github.com/AgentlyLabs/OpenFactory/blob/4bee32e19295a50c182a924d5b2e9419e9fc2b69/src/run.mjs) tracks reviewed Git state via a separate index/tree, passes role instructions, restricts ordinary Git pushes via process configuration, and checks whether a review altered files. Its [run contract](https://github.com/AgentlyLabs/OpenFactory/blob/4bee32e19295a50c182a924d5b2e9419e9fc2b69/docs/run.md) pins workflow definitions at start, pauses at questions and lead-controlled steps, and limits repeated execution of one step. Worktree separation is not an OS security boundary, and its own documentation says worker permissions control what they can do. Git protection is not a general external-effect gateway. A final-line review verdict is insufficient as independent acceptance. Notifications during an active step are not supported by this documented runner.

## What the developers actually measured

[Measurement report](https://github.com/AgentlyLabs/OpenFactory/blob/4bee32e19295a50c182a924d5b2e9419e9fc2b69/docs/measurements.md), earlier v1.0.0 work experiment on one small app per harness (24 sessions; six per arm):

| Measure | Claude + factory | Claude control | Codex + factory | Codex control |
|---|---:|---:|---:|---:|
| Working deliverables | 6 | 6 | 4 | 5 |
| Second-agent reviews | 6 | 0 | 0 | 0 |
| Elapsed seconds across six tasks | 571 | 150 | 261 | 253 |

The procedure changed behavior without a measured quality gain on that tiny set. Setup experiments used v1.1.0; a later team-edit experiment used evolving v1.8.0 builds. CI, PR and merge effectiveness in the work experiment were not tested. No inference-cost, independent statistical power, runtime security or energy claim for v1.22.0. Treat an audited configuration and a runtime outcome as different evidence.

## Recommendation: adopt interfaces, not another trusted framework

OpenFactory is a strong practical baseline for TJ's existing CLI subscriptions and a possible front end to [our Rust/Lean verified compound runtime](verified-compound-ai-spec.md). It already covers useful human-facing workflows. Do not duplicate account switching, terminal UI and role-file authoring before testing its suitability. Keep the small trusted execution gate responsible for typed graph admission, current grants, exact budget reservations, provenance/freshness, crash reconciliation and independent acceptance. A factory step is only a proposal unless its outputs meet these controls.

Combine with [LayerFS and proactive context propagation](workspace-context-coherence.md) only if they beat simpler worktrees and exact read manifests. A workspace revision and a context revision are distinct; both need checking when a reviewed change is published.

## Proposed later M6 benchmark

- Pin the same small synthetic repo, authorized fake workers, workflow, tests and resource limits. Compare plain Git plus scripted builder/test/reviewer, OpenFactory workflow runner, and verified adapter. Only use real subscription workers after the local fake-worker comparison and applicable authorization.
- Compile role and workflow files into explicit candidate IR. Map source revision and actor to read/execute/approve/commit contracts; reject unknown roles, ambiguous multi-role steps, unbounded loops, unmediated effects and missing terminal acceptance. Static lint is not a runtime gate.
- Compare independent hidden acceptance on held-out code tasks, review-skipping and stale-review attempts, mutated fixtures, changed requirements while work is paused, changed outputs after review, interrupted workers, unauthorized actions and malformed or missing verdicts. Inject known bad artifacts and check acceptance, not merely audit color.
- Count accepted jobs per CPU-second, elapsed time, setup/rework/review minutes, budget/usage, missed viable deliveries, false releases and per-agent calls. Require safe holds when evidence is incomplete. No external effects, real credentials or pushes in the test fixture.
- Use a minimal vendor-neutral adapter if it can enforce the same invariants. Evaluate OpenFactory's user interface separately. M2–M4 remain the critical path; don't replace their implementation with a new framework.
