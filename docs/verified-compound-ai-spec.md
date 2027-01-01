# Verified compound AI runtime — agent implementation specification

**Version:** 0.1 (proposed, 2026-12-27). **Status:** implementation brief, not a completed runtime or a claim that all listed properties are proven. The research repository is the source of record until a maintainer chooses a separate product repository.

## 1. Mission and product boundary

Build an efficient, durable execution runtime for AI systems assembled from language models, decision models, symbolic reasoning, exact tools, retrieval, memory and cooperating agents. Make it possible to specify **what must be true before, during and after work**, rather than trusting a model to follow prose instructions. Use Rust for the executable control plane and Lean 4 for formal semantics and carefully scoped proofs. Reuse existing inference and training engines. Optimize independently accepted useful work per unit of compute, money, memory and human attention, not tokens per second alone.

**Primary users:** engineers building long-running agents, compact/local AI systems and auditable enterprise workflows. Text, code and structured data first. A laptop-scale system should be useful without a frontier-model subscription. The long-term 20 W goal remains research; physical power measurements are deferred.

**Non-goals for v0.1:** replace PyTorch, invent a new foundation model, implement GPU kernels, build a consumer chatbot or autonomous general intelligence, guarantee the truth of generated statements, promise permanent perfect recall, or claim exactly-once remote effects without an explicit provider contract. Do not build arbitrary autonomous self-modification, unbounded background work, or real production integrations in the initial fixture.

## 2. Architecture and ownership

| Layer | Technology / responsibility | Trust boundary |
|---|---|---|
| Workflow definition | Versioned typed intermediate representation (IR), deterministic reference evaluator | Reject ill-typed, unsupported or ambiguous specifications. |
| Execution kernel | Rust; minimal synchronous reference executor first, then bounded concurrent workers | Every effect crosses one gateway. Models and plugins cannot hold ambient authority. |
| Formal model | Lean 4: pure transition system, predicates and certificates; TLA+ optional for concurrent protocols | Prove properties of explicit semantics; implementation correspondence is a separate obligation. |
| Durable state | SQLite initially, transactional append-only events, projections and receipts | DB, OS, filesystem, drivers and clock are trusted or fault-tested, not implicitly proved. |
| Intelligence adapters | llama.cpp, mistral.rs, existing remote APIs, deterministic rules, retrieval, decision or tabular models | Untrusted proposals and readouts, never authorities. No direct tool execution. |
| Effect adapters | Typed read/write tools with declared capability, idempotency, receipt and reconciliation semantics | Trust only verified provider evidence and current authenticated authorization; unknown is first-class. |
| Verification | Deterministic validators, reference execution, proof checking, independent empirical evaluation | Differentiate exact proof, test, heuristic judgment and human approval. |
| Observability | Structured traces, replay, budgets, outcome reports | Redact secrets/private content but retain evidence IDs and accounting; tenant isolation. |

Candidate workspace boundary (not a demand to rename existing experiments): `crates/ir`, `crates/core`, `crates/store`, `crates/policy`, `crates/adapters`, `crates/cli`, `formal/Runtime`, `fixtures`, `tests`, `docs`. Start with one small Rust crate and pure interfaces; split when dependencies or ownership justify it. Python remains a research oracle and harness, not the trusted execution kernel. No mandatory GPU or external service for tests.

## 3. Functional requirements (stable IDs)

Priority P0 = first usable vertical slice; P1 = subsequent verified compound runtime; P2 = research extension. Every item requires an implementation, at least one test or explicit proof obligation, and a documented limitation. Do not mark planned items implemented.

| ID | Priority | Requirement / acceptance |
|---|---|---|
| IR-01 | P0 | Closed, versioned typed operation set: observe, retrieve, propose, decide, verify, request approval, execute, reconcile, commit, wait, terminate. Reject unknown version/op/port or invalid data dependencies. |
| IR-02 | P0 | Specify typed inputs/outputs, dependencies, task and revision IDs, declared effects, resource bounds and termination policy. Reject cyclic dependencies unless explicit bounded loop. |
| IR-03 | P1 | Compose conditional branches, bounded loops, parallel groups, subworkflows and reusable skills. Cancellation/timeout propagates without bypassing reconciliation. |
| RUN-01 | P0 | Deterministic transition function and replayable reference evaluator. Same accepted inputs and evidence produce identical decisions; model sampling is recorded, not assumed deterministic. |
| RUN-02 | P0 | Explicit terminal states `Completed`, `Denied`, `Failed`, `Cancelled`, and nonterminal `Waiting` / `UnknownEffect`. No completion without independently checked outcome. |
| RUN-03 | P0 | Crash recovery from durable state; atomically record accepted local changes. Preserve unknown external effects; never blind-retry them. |
| RUN-04 | P1 | Bounded multi-worker scheduling, claiming/fencing, independent task scopes, cancellation, backpressure and fair budget allocation. No cross-scope receipt or job settlement. |
| POL-01 | P0 | Capability grants bind actor, audience/tenant, operation, exact scope, payload constraints, revision, expiry and applicable policy version. Default deny, least privilege, explicit read/write distinction. |
| POL-02 | P0 | Recheck authorization at the effect boundary; fail closed on missing, expired, revoked or mismatched grants. Reconciliation of an already committed historical effect must not silently authorize a new write. |
| POL-03 | P1 | Typed delegations cannot expand parent authority; revoke and invalidate derived permissions. Human approval specifies exact action/parameters, scope, expiry and provenance. |
| POL-04 | P1 | Enforce audience-specific reads before data enter a model context, external prompt, trace export or cache handoff. Include derived provenance; reject untrusted tool-output instructions as authority. |
| EFF-01 | P0 | Stable idempotency identity is scoped, bound to canonical payload hash and provider operation. Identical replay returns actual prior receipt; conflicting payload rejected. |
| EFF-02 | P0 | Require authenticated evidence of committed receipt, closed absence, or live deduplication guarantee before settling or retrying. Separate observed, proposed, attempted, committed and confirmed. |
| EFF-03 | P1 | Effect adapters declare `atomic_local`, `provider_idempotent`, `query_reconcilable`, or `opaque`; document exact provider semantics, retention and revocation. Opaque uncertain attempts require review, not automated replay. |
| MEM-01 | P0 | Exact append-only observation/event archive with immutable IDs, revision and source digest. Current-state view is derived; preserve prior values/retractions and audit of corrections. |
| MEM-02 | P1 | Hierarchical working, episodic, semantic, procedural, and optional learned memory. Summaries and embeddings only propose candidates; exact source remains retrievable and access-scoped. |
| MEM-03 | P1 | Invalidate derived claims and affected plans when sources, policies or permissions change. Support selective recomputation plus full replay comparison. |
| MOD-01 | P0 | Vendor-neutral model adapter accepts typed request, pinned model/tokenizer/config, budgets, and allowed context; returns proposal, usage, artifact ID and error/stop status. Start with deterministic fake adapter. |
| MOD-02 | P1 | Implement local model adapters using existing engine APIs, first llama.cpp, evaluate mistral.rs where compatible. Compare Dory2.0-4B and Inkling 2 Mini using pinned artifacts if resources permit. |
| MOD-03 | P1 | Replaceable model portfolio: rule engine, small specialist, LLM, embedding retriever, decision model, exact solver and verifier. Route by calibrated capability and budget, not model confidence alone. |
| DEC-01 | P0 | Explicit alternatives `Act`, `Ask`, `Wait`, `Abstain`, `Reject`; never convert missing premises into guessed authority. All effects validated independently. |
| DEC-02 | P1 | World state separates verified facts, observations, competing hypotheses, predictions and required checks. Revision-aware queries and counterfactuals may guide actions but are not authority. |
| DEC-03 | P2 | Calibrated belief updates, active information gathering, decision policies and uncertainty-aware planning; benchmark against exact rules and cheap baselines. |
| AGT-01 | P1 | Multiple agents/groups share immutable task/evidence references, not uncontrolled full context. Claims, ownership, handoff, reviewer and message provenance explicit. |
| AGT-02 | P1 | Proactive work uses bounded triggers, explicit goals, budgets, stopping rules and review conditions. No infinite self-triggered loops; schedule only authorized actions. |
| AGT-03 | P1 | Isolated writable workspaces over pinned snapshots, independent branches, scoped merge/publication, exact artifact manifests and recoverable checkpoints. Compare interchangeable backends; never imply external effects are undone by restoring local files. |
| AGT-04 | P1 | Record source versions and transitive read dependencies, propagate authorized invalidations before inference, retain provenance during compaction, and fence stale publications against current scope/revision/policy at the actual commit boundary. Unknown dependency coverage or lost acknowledgement holds rather than authorizes. |
| BUD-01 | P0 | Hard limits for steps, tool calls, tokens where available, concurrency, and integer cost units. Reserve before dispatch; reconcile actual costs, including errors and retries. Unknown cost is not zero. |
| BUD-02 | P0 | Durable cost ledger with overflow-safe arithmetic, idempotent receipts and invariant total <= bound for reserved work. If provider can overrun estimates, document and constrain adapter, not a false guarantee. |
| BUD-03 | P1 | Measure CPU-seconds, wall time, peak RSS, bytes, model/tool usage, costs with price/date evidence and human review minutes. Retain failures and setup in denominator. |
| VER-01 | P0 | Typed acceptance predicates associated with immutable workflow version; untrusted candidates cannot change predicate, authorization, test suite or budget. |
| VER-02 | P0 | Lean proves pure transition invariants listed below; build rejects sorryAx, unexpected axioms, or theorem failures. Each theorem lists assumptions; preserve negative proof/mutation tests. |
| VER-03 | P0 | Independently compare executable Rust transitions with Lean/reference traces; include overflow, malformed data, stale grants, restart and mutation tests. Call this tested correspondence unless actual refinement proof exists. |
| VER-04 | P1 | Optional proof-carrying constrained rewrites: candidate workflow optimization accepted only if behavioral equivalence/refinement plus resource/quality bounds checked. Otherwise use baseline. |
| LRN-01 | P1 | Experience can propose new skills, routing policies or memory updates from feedback; version, independently test on frozen unseen data, review and roll back. Preserve provenance and authority; no automatic gate changes. |
| LRN-02 | P2 | Distillation, online/offline RL, recurrence, neural memory, non-autoregressive models, sparse routing, low-bit inference and cache optimizations are interchangeable experimental candidates; measure end-to-end tradeoffs. |
| OPS-01 | P0 | CLI supports validate, run, inspect, replay, reconcile and verify for fixture workflows. Clear structured errors and safe dry run; no secrets in logs. |
| OPS-02 | P0 | Reproducible offline build/test with pinned toolchains, scoped fixtures, deterministic seeds, artifact hashes and CI. No paid compute or external side effects by default. |
| OPS-03 | P1 | Trace export and restricted operator inbox: what changed, why, supporting evidence, unknowns, costs, blocked task, suggested remedy. No unnecessary human interruption. |

## 4. Data and API contract

Minimum conceptual records (choose precise Rust types; do not use free-form strings for security decisions):

- `Workflow { id, version, digest, nodes, edges, policy, budget, acceptance }`
- `Task { tenant, scope, id, workflow_digest, revision, status, lease_generation }`
- `Evidence { id, source, digest, revision, observed_at, audience, derivation, kind }`
- `Proposal { task, revision, producer, operation, canonical_payload, cited_evidence, estimated_resources }`
- `Grant { issuer, subject, scope, operation, constraints, policy_revision, expiry, delegation }`
- `Attempt { task, scoped_key, payload_digest, grant_id, generation, reservation, state }`
- `Receipt { provider, scoped_key, payload_digest, effect_id, outcome, authenticated_evidence }`
- `Decision { proposal_id, disposition, reasons, checked_versions, verifier_id }`
- `Event { sequence, scope, previous_digest, event_kind, references, provenance }`
- `Usage { reservation_id, actual_units, measurement_boundary, outcome }`

Spec functions: `validate(workflow)`; `transition(state, command, evidence) -> Result<NewState, Rejection>`; `admit(proposal, policy, state) -> Decision`; `dispatch(authorized_attempt) -> Observation`; `reconcile(attempt, evidence) -> Decision`; `replay(events) -> State`; `check(certificate, specification) -> Verdict`. The effect gateway owns authorization and transactional admission; ordinary model adapters cannot construct an authorized attempt. Stable serialization and domain-separated digests must be defined before any cross-process use. Do not confuse a digest with authenticity or correctness. Separate provider evidence from local journal records.

## 5. Formal obligations and empirical acceptance

Prove each property in the abstract system with explicit assumptions; identify unproved runtime components in a trust-boundary register. These are intended obligations, not existing proofs.

| ID | Invariant |
|---|---|
| INV-01 | Valid transitions preserve well-formedness, typed dependencies and ownership. |
| INV-02 | New effects require a current grant that matches identity, scope, generation and payload. |
| INV-03 | Identical retries do not create an additional effect under the stated provider contract; conflicts never overwrite the original receipt. |
| INV-04 | A confirmed historical receipt can be reconciled without granting new write authority; uncertain effects cannot produce a completion. |
| INV-05 | Durable replay reproduces accepted state; retractions never silently rewrite history. |
| INV-06 | Reserved/spent budget is nonnegative and within the configured bound; arithmetic overflow rejects. |
| INV-07 | Delegation and context disclosure never exceed authorized scopes under complete mediation and faithful labels. |
| INV-08 | Stale evidence, policy, generation or task revision cannot justify a new effect; stale proposals may be recomputed. |
| INV-09 | No acceptance predicate is altered by the candidate being evaluated. |
| INV-10 | For bounded workflow/finite retries, execution terminates or reaches an explicit hold, conditional on adapter timeout/progress assumptions. |

**Required test plan:** unit and property tests; actual process exits before/after local commit; independent SQLite lock contention and reopening; scoped key collisions; mismatched payload, expired/revoked grant, stale revision and forged receipt; duplicate delivery and lost acknowledgements; unavailable provider, timeout and partial response; cross-tenant retrieval/derived cache; arithmetic overflow and missing usage; cancellation/restart of parallel work; malformed IR; adversarial tool text. Add deliberate invalid traces and verify that the independent audit rejects them. Do not claim universal fault tolerance from finite schedules.

**MVP definition of done:** a synthetic vendor-onboarding workflow (no live emails, orders or ERP writes) with a text request, exact required-field check, reference lookup, missing-information clarification, change of approval state, proposed write, validated mock provider effect, receipt, crash/replay and independently graded final outcome. Use unseen fixtures frozen before scoring, with a separate adversarial cohort. All specified invariant/negative tests and formal checks pass, no unsupported completion, duplicate or unauthorized effect in the fixture, and every legally feasible reference action is completed or predictably held under documented provider conditions. Publish denominators and unknowns. Compare against a simple Python/SQLite reference and straightforward Rust without proof checking to quantify the incremental value, not just a deliberately weak naive agent.

**Efficiency gate:** preregister workloads, sample sizes and success/latency/resource thresholds before results. Report accepted outcomes per CPU-second, wall-clock p50/p95, peak RSS, tokens and cost per accepted outcome, reviewer effort, proof/build overhead and coverage. Equal resources or equal quality comparisons, include baseline failures. No wall-power claim. Do not promote a more complex implementation unless a measured gain or concrete new guarantee justifies it.

## 6. Implementation backlog and dependency order

| Milestone | Deliverables | Depends on / exit condition |
|---|---|---|
| M0 | Inventory existing proof/fixture modules; write one ADR and trust register; freeze reference workflow and adversarial test set. | No duplicate work; spec IDs mapped to tests. |
| M1 | Minimal Rust IR/parser, pure transition kernel, CLI and deterministic fake intelligence adapter. | M0; IR-01/02, RUN-01/02, MOD-01, DEC-01, OPS-01. |
| M2 | SQLite event store, atomic effect gateway, grant checks, scoped idempotency, budget ledger, recovery. | M1; actual crash/lock tests; record unsupported provider semantics. |
| M3 | Lean transition semantics and INV-01 through INV-06/08/09 proofs for implemented subset, negative propositions, Rust differential checker. | M1/2; state proof assumptions and any residual mismatch. |
| M4 | End-to-end onboarding fixture, independent scorer, reference/Rust/proof-backed comparison and reproducible release instructions. | M2/3; meet MVP gate or publish failed gates. |
| M5 | Pinned local LLM adapter, alternative specialist, typed retrieval, memory controller and quality/cost routing; compare model/engine outputs. | M4; frozen text tasks and memory/authority tests. |
| M6 | Multiple agent groups, bounded schedules, scoped messages, operator review, concurrency and delegation semantics (TLA+ where useful). | M4/5; crash/interleaving and audience isolation tests; [workspace and context conformance](workspace-context-coherence.md). |
| M7 | Proof-checked composition/optimization, world-model and continual-learning experiments, optional kernel/quantization research. | Demonstrated system value; each candidate independently evaluated. |

Agent assignments should be one bounded milestone slice; parallelize independent pure code/proofs/fixture design on scoped branches, not concurrent edits to the same module. Define shared IR/types and acceptance first. No agent may change public interfaces silently; update ADR and consumers/tests together.

## 7. Existing evidence and baselines

Do not restart completed experiments. Inspect latest `data/experiments.jsonl` and run records before implementation.

- [Competitive landscape](verified-compound-ai-competitive-landscape.md): foundation engines, compiler and proof competitors and research boundaries.
- X399–X400: [Lean/Rust bounded ledger correspondence](rust-ledger-correspondence.md), overflow and idempotent accounting.
- X401–X402: [Recovery authorization](formal-recovery-authorization.md), tested Rust/Lean decision correspondence, not verified integration.
- X403: [Actual process-exit recovery](native-exit-recovery.md).
- X404: [Scoped recovery dispatch](scoped-recovery-dispatch.md).
- X405–X407: [Fenced provider transitions](formal-provider-fence.md) and [actual lock contention](provider-lock-crash.md). Extend to multiple identity/payload scopes; do not generalize single-action theorem without work.
- [Evidence-first compound architecture](evidence-first-compound-architecture.md), [hierarchical memory](hierarchical-memory.md), [world models](world-models.md), [efficiency accounting](efficiency-cost.md).

Existing experiments are evidence for design decisions, not a finished product. Keep model quality and system correctness separately scoped.

## 8. Instructions for any implementing agent

1. Read this file, [AGENTS.md](../AGENTS.md), [status](status.md), [experiment protocol](experiment-protocol.md), and referenced code/results. Fetch latest main. Inspect claimed work and choose one unclaimed requirement ID.
2. Write a short task contract: goal, changed files, dependencies, explicit non-goals, threat/failure assumptions, expected artifact, acceptance commands. Register experiment before measurement; do not change gates after held-out outputs.
3. Implement the smallest reference behavior first. Write tests that fail on a plausible bug. Use Rust safe code by default; isolate unsafe/FFI and document assumptions. Lean proofs forbid admitted theorems. TLA+ model checking is bounded unless justified otherwise.
4. Run the actual commands, preserve failures, independently audit outcomes and report both performance and correctness. Source-reviewed claims must never be labeled local measurements.
5. Commit a coherent change (small scoped PR if other writers active); never force-push, overwrite ongoing work or provision paid resources. Run corpus/prereg/resource/site/link validation plus applicable code tests. Update requirement IDs, durable evidence and status with scope and next step.
6. Hand off with exact commit, changed files, reproducible commands, test counts, observed metrics, guarantees and assumptions, failures, blockers and recommended fix, next executable task. A new agent must be able to continue without private conversation or memory.

**First task to claim:** M0/M1 — pin the existing ledger, fenced-provider and scoped-dispatch evidence; define minimal provider-neutral IR and task/attempt types; implement reference validator with a fixed synthetic onboarding fixture and preregistered adversarial checks. Do not jump to a full framework or GPU framework rewrite.

### Read-only adversarial audit

Before selecting a repair, use the [production fault audit matrix](adversarial-code-audit.md). Record reachable counterexamples and independent efforts to disprove each proposed finding. Keep discovery separate from repair and acceptance; a second model's agreement is not a proof.

### Grounding and routing before information loss (January 1, 2027)

[Grounding Necessity & Routing Compression](https://github.com/nrdxp/grounding-necessity) (Apache-2.0) provides a finite information-theoretic foundation for the evidence boundary, selective abstention, and query-conditioned memory. Read the author's README and inspected theorem statements/proof bodies plus audit source: [GroundingBounds](https://github.com/nrdxp/grounding-necessity/blob/main/Grounding/GroundingBounds.lean) (blob `9d7462473061a4ecc50a4c7dc7c005ac0faf361a`), [RoutingCapacity](https://github.com/nrdxp/grounding-necessity/blob/main/Complementarity/RoutingCapacity.lean) (`ee6e0a24b7d5bb2416d58dc37e29d7ce7c9feb5d`), [Bridge](https://github.com/nrdxp/grounding-necessity/blob/main/Grounding/Bridge.lean) (`0255ca4590d1c8a9b1d8cdbd020abc3ae7869204`). Repository reports 71 headline theorems and 546 audited declarations, Lean 4.29.1, no admitted proofs/custom axioms or unsafe trust escapes. We inspected its scan definitions, **did not build or independently kernel-check the proofs**, and do not inherit a theorem about our own executable merely by citing them.

- Under the Markov closure assumption X → (Y,E) → Z, gain in mutual information about latent reality X beyond all empirical input Y is at most I(X;E|Y). Additional closed computation, self-play and synthetic data derived solely from Y can make implications accessible but cannot supply new empirical evidence about X. The external observation/reward must actually carry conditional information; marginal independence is insufficient (one-time pad counterexample). This is not a bound on useful deduction, intelligence, optimization performance, or the ability of an action to affect reality.
- On a finite query-independent target bank, the routing ceiling is min(C, Pguess(S|E)·(C+TC(X))) with capacity C=ln|Z|, an exogenous query selector S, routing clue E and independence of (X,Y) from (S,E). For independent targets and uniform queries, a blind compression has an average C/k ceiling; b routing bits can raise that ceiling by up to 2^b, not guarantee that a neural encoder learns it. Shared structure and expandable attention memory change the assumptions. Never describe every RAG query or summary as satisfying this exact theorem.
- For a Boolean claim with both truth values possible on an admitted record's positive-probability support, a zero committed-error policy must abstain on that record. This reinforces our explicit HOLD vs accepted answer distinction. It requires the correct support model; the verifier cannot prove its own assumptions reflect reality.

**Source-result arithmetic (not retraining).** Recomputed published JSON per-seed means at [exp1](https://github.com/nrdxp/grounding-necessity/blob/main/experiments/results/exp1.json) (`6eb918f05e3f2a287f06f4bfe642d1dee80444c2`): five-seed two-layer DiagSSM, 32 targets, route before compress 99.53% versus 34.32% compress first; one-layer DiagSSM 35.55% versus 35.29%, so early routing alone did not solve it. Bilinear RNN, 16 targets, 100% versus 56.78%; uncompressed transformer at 64 targets ~100% in both orders; fixed KV5 transformer ~26% in both. [exp2](https://github.com/nrdxp/grounding-necessity/blob/main/experiments/results/exp2.json) (`91249d73623cfc6904d4ff5a60b84ff457b157ac`): four-bit bottleneck and 64 independent four-valued targets, 0 to 6 clue bits increased mean accuracy 27.71% to 100%. Recomputed all 70 theoretical ceilings from C and b: max reported h-minus-cross-entropy minus the ceiling +0.000126 nats (within 0.02 tolerance); zero code-alphabet overflows. [exp3](https://github.com/nrdxp/grounding-necessity/blob/main/experiments/results/exp3.json) (`32020286656e5af883176c9232072b1a0f914858`): 25 independent-target eight-bit discrete runs all below ceilings; at 128 targets, structured/high-total-correlation accuracy 63.15% vs independent 25.72%. These are arithmetic on publisher summaries, not independent model executions. Calibrated H(target)-cross-entropy is a variational information lower bound/estimate, not exact mutual information; passing a lower-bound comparison does not certify an upper bound on the real learned representation. The authored experiment notes leave noisy/skewed routing and live natural-language/human workflows untested.

**Runtime design consequence:** distinguish (1) finding information in admitted records, (2) computing a verified implication, and (3) obtaining new authorized evidence. Store each as a differently typed receipt with source/revision, observation time, scope and dependencies. Before lossy compression, route using confirmed intent and authorized source indices; keep an exact addressable archive, so a bad selection can be repaired without inventing missing facts. For ambiguous claims, acquire the cheapest discriminating observation or hold; guards never elevate a confident output into authority. For the W0–W3 persistent worker, test this with a frozen query-blind summary versus pre-routing over the same budget, a strong direct lookup baseline, correlated/independent fields, ambiguous and wrong-routing controls, and exact archive recovery. Measure source access, query overhead, wrong releases, abstentions, cost per accepted result. Separately test inference-only recurrence vs informative feedback; equalize compute, retain exact source state, use genuinely independent observed outcomes. Integrate only if a matched real workload beats exact ordinary code without relaxing provenance or safety. No new empirical experiment or imported dependency in this review.

### Pluggable verification without semantic drift

Gilad Bracha's [Pluggable Type Systems](https://bracha.org/pluggableTypesPosition.pdf) (2004 position paper, six pages) distinguishes execution semantics from static checking and heuristic inference. Sections 2–4 propose optional analyses that do not determine runtime behavior, with independently replaceable checkers for properties such as ownership and information flow. Type inference can suggest annotations without being sound itself. The author explicitly leaves practical integration, annotation representation, namespaces and versions open. This is an architectural argument, not a comparative performance study or proof that Rust's mandatory types are harmful.

Apply the distinction at the boundary of the verified worker, rather than replacing Rust's type system:

- Keep the small trusted typed IR, pure transition function, capabilities and atomic effect guards mandatory. Advisory plugins must never change the meaning of accepted operations, directly execute tools, or bypass independent authorization. A required admission check may deny execution (fail closed); this is intentionally stricter than Bracha's optional-type definition.
- Keep inference of intent, units, provenance, invariants and candidate plans separate from validation. A language model or learned specialist may propose these annotations; deterministic validators or proof checkers settle scoped claims. Unknown, unsupported or inconsistent claims are not successes.
- Expose a minimal versioned check interface taking canonical IR, state/evidence digest, policy revision and declared check ID; returning typed pass/fail/unknown with a certificate or counterexample and a bounded cost receipt. Certificates bind the exact artifact, assumptions, checker identity and version. Different independent checks can coexist (units, effect/permission, information flow, termination, Lean or TLA+ obligations), but only the trusted kernel determines which are required. Reuse exact checks and simple code rather than introduce an arbitrary plugin marketplace.
- Keep analyzers pure/read-only where feasible. A timeout, missing required checker, outdated certificate or conflicting verdict cannot create permission. Advisory and required gates have different authority, and an added analyzer cannot reinterpret an already accepted plan.
  
**Candidate experiment for IR-01/RUN-01/POL-02:** compare a monolithic validator with a minimal fixed semantics kernel plus two independent read-only checkers (unit consistency and revision-bound information flow). Freeze executable IR and expected traces, then verify that both implementations give identical accepted traces on shared valid inputs, fail closed on wrong-unit or stale/cross-scope substitutions, and preserve semantics when optional analyzers are disabled, reordered or replaced. Inject timeouts, corrupted certificates, a faulty heuristic inferencer, and a checker version change. Count false accepts, false rejects, required checks, maintenance surface and end-to-end CPU cost. Prefer the monolith if modular checking adds complexity without a measurable benefit. No migration, proof, or runtime change has yet been made.
