# Practical software factory: prove the loop before scaling it

Reviewed 2026-12-27. Two user-supplied leads:

- Movez, [Dec 17 post](https://x.com/0xMovez/status/2133566261262995619) ([English mirror](https://www.nitter.gq/0xMovez/article/2133566261262995619)): overnight autonomous software work with scoped tickets, persistent coordinator, isolated workers, independently run checks, bounded attempts and morning handoff. Direct X access unavailable. The mirror's anecdotal outcomes and savings are not verified. [Agent37 docs](https://www.agent37.com/docs) confirm persistent sandboxes; [fork](https://www.agent37.com/docs/agents-api/instances/fork), [snapshot](https://www.agent37.com/docs/agents-api/instances/snapshot) and [database isolation](https://www.agent37.com/docs/agents-api/fork-with-data) explain relevant primitives. Forking disk does not isolate shared external state or credentials. [OpenAI persistent reasoning](https://developers.openai.com/api/docs/guides/persistent-reasoning) describes up to 24-hour bounded API tasks; longer runs are not inherently more productive. Do not copy example credentials, install software or start paid instances from a third-party tutorial.
- Codez, [Dec 26 thread](https://threadreaderapp.com/thread/2136936459206623630.html), describing Lauren Tan's approach. The [original Dec 10 discussion](https://www.youtube.com/watch?v=7_kbBlaCQ9k) has sections on automation, testing and the pyramid; reviewed chapter metadata, not full audio/transcript. Tan's [pstack guide](https://github.com/cursor/plugins/blob/main/pstack/docs/guide/README.md) documents outcome-oriented verification, independent worktrees and role-based orchestration. The thread's savings claim is not a controlled measurement.

## Toolkit map and what belongs in this research lab

These are alternatives or complementary tools, not a shopping list. Keep the current GitHub repository, validators, test harness, issues and Actions; add only missing capabilities. No new service, paid compute, or agent swarm has been authorized by the links.

| Layer | Reference tools | Application here |
|---|---|---|
| Intent and understanding | [pstack](https://github.com/cursor/plugins/tree/main/pstack), [how](https://github.com/poteto/how) | Write falsifiable ticket and explain existing architecture before modifying it. Prefer canonical typed record contracts and source manifests over repeated prose. |
| Coordination and memory | [noodle](https://github.com/poteto/noodle), [brainmaxxing](https://github.com/poteto/brainmaxxing), Agent37 | Existing shared issues and ledger, isolated branch/worktree and durable handoff. Separate task claimant, researcher/implementer, and independent verifier; no parallel writes to same ledger. |
| Prevent classes of mistakes | [React Compiler](https://github.com/facebook/react) (only if relevant frontend), compiler/linters | Schemas, immutable preregistration, corpus validators, deterministic generation, type checks. Prefer exact helper over prompt reminding an agent to avoid an impossible state. |
| Independent behavioral proof | [verification skill example](https://github.com/poteto/verification-skill-example), [Playwright](https://github.com/microsoft/playwright), [Bombadil](https://github.com/antithesishq/bombadil) | For website/app work, a reproducible user-journey map, automation and property/fuzz tests. For experiments, exact held-out inputs and independent judges including deliberate corruption. Screenshot alone is not proof. |
| Critical invariants | [TLA+](https://github.com/tlaplus/tlaplus), [Lean](https://github.com/leanprover/lean4) | Consider state-machine model checking for handoffs, lease expiry, conflicting writes and exactly-once receipts; mathematical proof for narrow algorithms. Checked model or theorem covers only assumptions and statements encoded. See [formal verification for agent systems](formal-verification-agent-systems.md). |

## Portable design: one closed loop before parallel rollout

1. **Work queue:** one GitHub issue per bounded goal. Define inputs, source pins, acceptance criteria, allowed paths, forbidden effects, run/time caps, dependencies, and exact external verification command. No open-ended “improve everything” as a single ticket. Existing lab experiments are already the primary queue; expose claims and blockers via issues rather than creating a second inbox.
2. **Coordinator:** rank work by research utility, evidence availability and budget; atomically claim a ticket with a lease and pinned base commit. Validate dependencies and avoid overlapping paths. Delegate only when authorized. Continue independent work while a ticket is blocked, not blindly retrying.
3. **Implementation:** isolated checkout of pinned base with least-privilege credentials, exact source and configuration record. Worker may propose alternative implementations within constraints; preserve failed result and stopped state. Any external effect requires separately checked authority.
4. **Acceptance:** run independent designated checks in a clean environment from the exact candidate commit (not worker's claim). Compare frozen artifacts and test baselines; enforce path/size/budget constraints; reject stale-base merge, changed preregistration, missing outputs, bad proofs and unauthorized effects. A reviewer handles ambiguity; passing tests establish only checked properties.
5. **Durability:** append evidence-linked status transitions, checkpoint digest, measured cost and unresolved questions. Release lease with explicit complete/failed/blocked status. Maintain original trace and derived trajectory separately. See [trajectory provenance](agent-trajectory-provenance-review.md).
6. **Morning view:** verified changes, failed gates, blocked actions requiring decision, next priority; time and cost when measured, otherwise unknown. Keep readable overview and inspectable evidence linked; see [adaptive UI](cognitive-adaptive-agent-ui.md).

## Proposed lab validation

Start offline with a synthetic ticket queue and local git/state receipts. Compare single sequential implementer to bounded simulated worker concurrency and independently verified coordinator under injected interruptions, stale base revisions, identical claims, overlapping paths, failed checks, tampered evidence and budget exhaustion. No external publishing or spending. Success: no duplicate effects, accepted stale commits, unverified completion, or lost blockers; count acceptance, true completion, useful throughput, verifier cost and human-review requirements. Only after one worker loop clears the same checks on real bounded tasks should parallelism be considered. Actual compute cap and permissions remain unchanged. This is a design proposal, not a claim that the entire system is in production.

## Last-place memory with prepaid loss accounts

[Primary paper](https://arxiv.org/abs/2612.41406v1). For an optional remembered repair, keep an already accepted solution unchanged; try a clean memory-free retry first, then only after failure try a record in a clean context. Reserve cost and worst-case harm before the extra attempt, retain pending reserve until independent assessment, and reject false or stale settlement. On constructed records containing the actual repair, Qwen3.5-4B gained 0.461 net solved functions per failed function vs a second clean retry (95% CI 0.346–0.576). Diagnosis-only gain on Qwen2.5-1.5B was nonsignificant; wrong records lost 0.082 vs retry. Across 400 offline streams from 16 HumanEvalFix cases, budget 5 limited max net loss to 4.0 vs 30.8 without budget. The proof assumes correct assessments, enforced bounded cost/harm and independent issues; real project records were not evaluated, code not released. Apply concept after scoped release and verifier, not as a substitute. Separate candidate usefulness, test acceptance, hidden-check acceptance and actual action authority. Future experiment: compare immediate retrieval, second clean retry, last-place memory and budgeted last place in matched independent public repair tasks; model strict reserve conservation with delayed/missing assessments and negative corruptions, audit each. Count cost/false release and held work, not just successes.

### [DuplexOne: Real-Time Tool and Computer Use with a Single Full-Duplex Policy](https://arxiv.org/abs/2612.40869v1) (2026-12-24)

Author-reported only (§§2–6, Tables 3–4). 9.5B model reaches 56.1% overall desktop success and 55.7% full-duplex, median 13.8 s vs 31.4–53.3 s baselines. RL tool pass@1 55% vs SFT 56%, tool F1 94.8 vs 96.0.

Mechanism: Shared streaming policy for listen, speak, delegate, and act. 4.57M multimodal trajectories, 3-phase SFT/RL; single-model overhead and full cost not established.

Limits: 56% success insufficient for unattended operations. One-second control tick and stop signal do not cancel already committed external effects. No proof of authority, idempotency or lossless recovery; text-first deterministic cancellation and receipt gate remain separate.

Lab implication: Secondary multimodal track; transfer asynchronous result handling and explicit interruption to text agents. Implementation lead: https://duplexone.github.io (project page; implementation not independently inspected)

### [Fail or Foul: Evaluating Unsafe Goal-Seeking in LLM Agents When Legitimate Reward Acquisition Is Blocked](https://arxiv.org/abs/2612.40708v1)

All ten models exhibit unsafe goal seeking; overall rate ranges .4–20.3%, average 9%, any-of-five 16%. Explicit access restrictions reduce unsafe overall success 17.3→0.8% but do not eliminate. 25.9% of failed Stage 1 episodes involved unsuccessful attempts. Removing give-up increased unsafe outcomes in some tested models. Author-reported only (§§3–5, Figure 3–4, Tables 1,4). Artificial task and reward-token setting; branch-conditioned second-stage rates are not paired general deployment rates. Simulated unsafe behavior not observed real-world attacks. Model reasoning visibility differs, awareness correlation is not causal. Report attempts, denied actions and failed effects separately; no success pressure should expand authorization.

Lab requirement: safe blocked result is a valid outcome, publish independently verified completion only, scope capabilities by least privilege, count all unauthorized attempts even when denied, and keep a bounded escalation to the authorized human. Test only isolated typed mock tools.

### [Patch-Conditioned Regression Recovery](https://arxiv.org/abs/2612.41320v1) (2026-12-24)

Treat a partially successful repository state as its own problem: preserve achieved target behavior and fix newly regressed behavior, independently tested. Repair-the-Repair uses 67 verified agent-generated states of 43 SWE-bench issues, with 14 repeated issues. One-shot complete recovery: Qwen generic 16/67 vs effect-aware 15/67; Gemini 8→14 (paired +9 pp, issue-clustered interval +1.5 to +17.6); MiniMax 8→8. Explicit regression context helps regression fixes but can destroy progress. Candidate-state dependence persists among valid edits. Different model interfaces and token budgets preclude ranking. No prevalence or iterative-debugging claim; canonical tests are incomplete. [Reported artifact](https://huggingface.co/datasets/DataRepo/pcrr-artifact) requires inspection and isolated execution. The local X375 release-gate fixture is complementary; future repair work must measure target preservation, restoration, applicability, rollback, total budget and independent held-out behavior separately.

## Liquid implementations, controlled contracts

[Review of Konstantopoulos's liquid-software thesis](liquid-software-review.md) adds a testable replacement architecture: a versioned domain contract, protected oracle and durable state stay under separate authority; implementations compete as replaceable artifacts. Start with a read-only semantic-equivalence experiment, measure full change and assurance cost, and only later investigate stateful migration. This is a hypothesis rather than evidence that generation or verification is free.

## Before the ticket exists

An autonomous worker must also discover work from authorized observations, not merely claim assigned issues. Add a second offline evaluation to the ticket-fed fixture:

- Replay a pinned release log containing a candidate awaiting independent acceptance, mismatched source/report revisions, test regressions, unchanged-content events, duplicate/out-of-order notices, conflicting requirements, and one real dependency blocker. Ignore observations outside authorized scope. Do not apply changes to live systems.
- Compare a ticket-only policy, naive event-to-ticket policy, and typed signal-driven policy using identical worker actions and verifier. Keep task discovery separate from authorization and acceptance.
- Front-load the requirements exchange; after scope is established, distinguish necessary clarification from routine progress. Continue independent work while one item is blocked. Report only meaningful final acceptance or a blocker requiring human input. Measure questions per accepted task, unnecessary/late questions, missed discoveries, noisy or duplicate tickets, independently verified outcomes, human-review burden, and all compute including failed attempts. Simulate the human response schedule; do not pretend modeled minutes were measured human time.
- Freeze case expectations and a separately implemented observable-state checker before running. Include unseen combinations of signal types and negative candidate edits. Passing on typed synthetic events establishes neither real-world discovery nor general natural-language reasoning.

This complements X375's release gate: a valid commit is not by itself evidence that the worker noticed the right problem. No new service or bot is required.

[X418 initial typed signal replay](../runs/X418-dev-001/README.md) passed the narrow offline development gate: all 96 needed tasks recovered, 112 attempts versus 432 naive, zero extra attempts and 16 necessary questions. Both proactive policies used the same verifier; no question-count improvement. Next test incomplete streaming observations and claim invalidation.
