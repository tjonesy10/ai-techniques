# Persistent AI worker: integrated milestone

Approved direction, 2026-12-28. Consolidate findings into one useful persistent system rather than optimizing isolated capabilities indefinitely. The primary question is whether a compound system with small models can beat a larger plain agent at sustained work, at matched authority, outcome quality, and full-system cost. A result from a deterministic fixture is not evidence of superiority to an LLM.

First vertical slice: a seven-day analytics assignment. Several internal reports are requested; source data, requirements and evidence change, including incomplete and conflicting instructions. The worker maintains report obligations proactively, revises current reports on source changes, requests only necessary clarification, executes actual typed read-only SQL, publishes verified local artifacts, retains prior revisions, and resumes after an interrupted process. No emails, real data or external effects.

## Staged exits

1. **W0 (X423):** reproducible local persistent worker with exact observations and trusted typed goals, independently graded week replay, real SQLite transactions and crashes. Freeze the fixture, source data and evaluation before scoring. This is accelerated synthetic time, not a claim of running for seven calendar days. Use exact replay as a strong deterministic baseline.
2. **W1:** bridge text inputs to typed proposals. Candidate generation via pinned Dory2.0-4B and Inkling 2 Mini and a simple lexical/parser baseline. Use the same frozen inputs, tools, allowed actions and budgets; separate interpretation/intent correctness from verification. Invalid or uncertain output holds. Do not give one arm the correct parsed contract while the other must infer it from text. Measure whole inference cost including failures, cold boot and storage.
3. **W2:** compare same-model plain context/agent, exact world-state/retrieval, and compound routing under matched access. Both arms have the same independently frozen outcome grader; oracle parsed-state arm is separately labeled diagnostic. Test actual mixed workload with independently sourced text and structured data, fresh tasks, paraphrases, conflict, late corrections and revised requirements. Include simple deterministic baselines. Compare larger-model baseline only when actually available/authorized, not a claim inferred from model size. Register models, budgets, model availability, tool access, and metrics before each run.
4. **W3:** integrate the existing Rust kernel and Lean theorems ([runtime specification](verified-compound-ai-spec.md)), separately evaluate model output and implementation correspondence. Pin toolchain, prove closure and replay semantics on the relevant abstract subset, verify Rust/Lean/reference trace correspondence and negative proofs. SQLite and external adapters remain explicit trusted components. No claim of formal verification until checks run.
5. **W4:** run a calendar-week assignment with daily observations and independent acceptance, using repository checkpoints across disposable environments. Report every day, interruptions and final artifact; no synthetic week called a live week. Prove value against simple agent on complete work, not raw token speed. If hardware/tools unavailable, keep durable progress and state the exact gap.

Do not replace the existing Rust/Lean work or small-model harness. Keep adapters replaceable; use local CPU when feasible, no paid compute or power measurements. Prioritize this integrated milestone on scheduled wakes, with the regular alphaXiv scans maintained.

## W0 contracts

The input side is a trusted fixture event log with unique event IDs and monotonically applied source revisions. Requirements are evidence versions: current greatest revision, equal revision identical meaning is redundant, unequal meaning is a conflict, absent scope is incomplete. All observations remain in the append-only log. Current artifact is tied to task ID, exact requirement revision, source revision, canonical plan and result. Unknown/ambiguous task stays held; asking once per unresolved requirement revision and reason avoids repeated interruptions. Local mock delivery is only a stored receipt, never external publication.

SQLite persists ingested events, source rows, current source revision, current task observations, report receipts, questions and daily outcomes. Day processing is atomic; retry checks the exact day digest. The worker derives obligations rather than relying on a list of requested follow-up tasks. A same-day conflicting replay is an error. Read-only templated SQL uses only admitted scopes and aggregate names. Acceptance must recompute from current source within the same transaction; a proposal is not authority. Independent audit uses a separate Python interpretation of the fixture and source rows, not the worker implementation.

The deterministic candidate is a reference for the eventual model adapters. It always receives structured fixture events, not natural language; no claim of understanding. The world state/decision/verification boundaries are intentionally small. The event log is exact, working state is a projection, and receipts constitute episodic outcomes; no neural retrieval or new learned policy yet.

## Relay exploration extension

The user supplied [Swarm Scaling Laws](swarm-scaling-review.md) after approving this milestone. Test disposable exploration legs with verified artifact handoff where an objective optimization task stalls; maintain authoritative operational memory and budgets outside every leg. This is a separate W2/W3 experiment, not a change to W0 gates.

## Skill distillation extension (W2)

[Project 90 review](project-90-review.md) records an independently authored small-model skill corpus and acceptance-contract audit. Reuse audited skills and test them on fresh, never-tuned text and structured cases with matched tool/scaffold access, direct deterministic baselines and adversarial per-field verification before integrating them. W4 measures real task frequency and accepted outcomes, not taxonomy coverage.

## Agent-facing service extension

The [MCP service-contract review](agent-facing-service-contracts.md) defines a mock provider benchmark for versioned affordances, deterministic pricing estimates, stale/ambiguous errors, scoped previews, actual receipts and consent-gated feedback. Evaluate under the same independent outcome gates in W2/W3; no external service writes.

## W2 external proposal bottleneck

[X428](../runs/X428-dev-001/README.md) expanded lexical SQL enumeration to 5,000 candidates per case. Exact pool coverage reached 6/24; top ten remained 1/24, so no further forced-choice model test is justified on that grammar. Next use schema-linked typed AST edits or direct model proposals, independent structural and outcome checks, and a new disjoint text workload.

## W4 calendar trial in progress

[X429](../runs/X429-calendar-001/README.md) begins an actual daily laboratory evidence-monitor assignment on Dec 28. It uses the live changing repository ledger, persistent projections and a full-rebuild comparator with independent relational audit; typed inputs only. Commit a daily receipt on each eligible date through Jan 4; no historical backfill or premature calendar claim. See the [frozen protocol](persistent-worker-calendar-week.md).

[X430 field cards](../runs/X430-dev-001/README.md) tests external Project90 text directly, not SQL enumeration. Brief skill improves Dory 5/14 to 8/14 exact but regresses two; weak source presence accepts 14/14 adversarial wrong fields, strict labeled match retains one. Next constrained JSON plus independently checked field spans and corrections on a fresh external set.

[X431 source indices](../runs/X431-dev-001/README.md) resolves the literal-copy bottleneck on a separate external skill (5/18 raw vs 17/18 indexed; 36 forwards), but the deterministic ranked parse is exact all 18. Keep parser-first on this grammar, use a new difficult source to measure model contribution. Weak source presence still accepts every wrong alternative.

[X432 nested tool plans](../runs/X432-dev-001/README.md) compares real Dory 1 vs 4 loops on 12 external NESTful arithmetic tasks: 0→1 strict accepted, 10→7 executable, ~2x CPU; depth gain and cost fail. Independent source outputs agree 12/12, structural and wrong-result controls rejected. Next fresh cohort compare whole plan versus typed incremental next-step execution with a bounded total budget; preserve semantic acceptance separately from syntax.

[X433 incremental result feedback](../runs/X433-dev-001/README.md) on fresh NESTful tasks: position-aware grammar removes 3/8 self/forward cases and gives 8/8 executable vs raw 5/8; numeric outcome stays 1/8. Feedback gives 0/8 numeric, stops at six steps on every case, 3.15x CPU vs position. No strict accept in any arm. Move away from scaffold inflation; first establish task competence and keep structural constraints separate from semantic acceptance.

[X434 typed receipt eligibility](../runs/X434-dev-001/README.md) extends W3: six Lean theorems and 16,384 Rust/Lean/oracle cases on authenticated receipt/current read binding. Actual cryptography, concurrent authority and persistence remain separate trusted boundaries. Next integrate into local mock HMAC+SQLite.

[X435 authenticated receipt adapter](../runs/X435-dev-001/README.md) progresses W3: 78 exact local mock histories repeated; real SQLite lock/crash boundaries and HMAC verification, not a deployed trust root.

[X436 decision-model domain risk](../runs/X436-dev-001/README.md) extends W2 external evidence: seven public model outputs, 1,814 cases, six held-out domains and five policies. Consensus pooled risk is misleading; require independent semantic acceptance and separate current authority.

[X437 peer evidence gate](../runs/X437-dev-001/README.md) extends W2/W3 on real published traces: exact log delivery blocks unsupported approval but destroys useful coverage on the constrained channel and still admits 203 source-wrong outputs unconstrained. Reference regrading agrees 8,160/8,160. Next integrate trusted evidence side channel with typed reference checks and current authority independently of peer messages.

[X438 authenticated semantic proposals](../runs/X438-dev-001/README.md) integrates a trusted independent check inside X435 local settlement. 120 fresh external answers, 85 correct/zero wrong with privileged reference, 720 corruptions denied, four abrupt exits, six gates and previous X435 regression exact. Next combine with the actual persistent report worker and evolving SQL snapshot; no general semantic verifier claim.

[X439 live authenticated report settlement](../runs/X439-dev-001/README.md) joins W0 and W3 in one actual SQLite provider and Rust authenticated gate: eight accelerated histories, 168 decisions, 96 settlements, 264 stale holds including 40 equal numbers, 384 mutation controls, 12 actual crashes and 8 lock probes, six gates. Next formal current-report binding and external text/structured tasks. W4 calendar week still underway.

[X440 external memory integrity audit](../runs/X440-dev-001/README.md): all 2,900 published trace rows and 1,600 scored assertions reconstruct; 1,500 rows unscored, including 1,000 nominal trust-denominator units. Recall absence and native authority markers are separate; secret scan coverage differs. Next integrate actual native scoped procedure promotion/revocation and lineage in worker, using the seven external contracts and positive controls (not a rerun of the reviewed systems).

[X447 conversational intent](../runs/X447-heldout-001/README.md) advances W1 on a narrow externally annotated financial task. Current-question specialist 24/24, recent-question specialist 19/24, Dory all B across 72 principal prefills (12/24 each ordering); contextual CPU/correct 257.1x specialist. No adoption or authority, no whole-workflow competence. Next independent multiclass/ambiguity and verified confirmation prior to settlement.

[X448 scoped confirmation](../runs/X448-heldout-001/README.md) extends W1: fresh ConvFinQA report-disjoint six-label slice, confirmed top2 151/159 vs full 159/159 with 3 vs7 exposed choices; calibrated set 137/159 fails coverage. Local HMAC and SQLite reject 3,200 stale/scope/option/tamper cases, 800 replays match; source-label oracle user, not actual human or report execution. Next independent ambiguity source and bind verified intent receipt to W0 report revision.

[X449 recorded clarification](../runs/X449-heldout-001/README.md) tests external reply comprehension: 121/152 typed facet recovery vs lexical 118/152; compact top2 coverage 135/152 fails. [X450 typed correction facade](../runs/X450-dev-001/README.md) connects explicit selected/corrected plans to real W0 report generation. 48 synthetic histories, 240 exact SQL reports, 16 process exits, six gates; current intent survives source-only changes but current report does not. Trusted fixture HMAC, no real user or end-to-end tool access constraint. Next bind actual text proposals and single runtime ingress.

[X451 external SQUALL](../runs/X451-heldout-001/README.md) connects actual questions and tables to X450: binary projection only covers 77/496; 71 correct top1, six simulated corrections, 154 exact real SQL reports with source update/replay. Five of six gates, coverage fails. Next generic typed schema-addressed plan catalog and separately frozen external transfer.

[X452 generic schema plans](../runs/X452-dev-001/README.md) removes the fixed binary representation at the trusted typed boundary: 64 synthetic histories, 320 exact SQL reports and 704 holds; six gates. Current schema digest changes require explicit re-approval independently of source-only updates. Next genuinely held-out external language/structured data, then crash/Lean correspondence.

[X520](../runs/X520-dev-001/README.md) integrates two real typed report workers with independently approved ordered inputs and a replaceable parent arithmetic proposal. Exact child approval/source and result checks precede publication, including real pre-/post-commit interruptions. All six gates passed. The final-only ablation admitted 60/72 bad candidates per replay. Next qualify external text-to-typed multistage proposals, independent intent remains required.

[X536 actual conversational calculation handoffs](../runs/X536-dev-001/README.md) integrates source-assisted numeric programs from 48 real ConvFinQA report dialogues into durable X523 publication. Both arms produce 105 exact scoped receipts, 52 literal observations, 24 total process exits recovered. Prefix reuse saves candidate operations but increases total CPU; retain direct calculation with independent verification. No language interpretation or real authority claim.

[X565 revision-bound fitted-head transformation](../runs/X565-dev-001/README.md)
provides W1 a narrow compatibility primitive for known affine feature
revisions. It preserves learned-head scores, but not necessarily task
truth. Compile only source-authorized coordinate maps and keep old
artifacts immutable; make current encoder revision part of applicability.
A future real migration must demonstrate score-bound fidelity, unchanged
semantic acceptance, and end-to-end worker economics. No W1 adoption yet.

[X566 LongMemEval-V2](../runs/X566-dev-001/README.md) provides an external
W1/W2 memory evaluation candidate, but 55 dynamic-state enterprise
questions are only one connected source-exposure group, even at medium
tier. Do not tune on a question-row split then claim independent
transfer. A same-haystack comparison may measure practical cost/quality
after text-only evidence adjudication and oracle reader competence.
No trajectory or reader test yet; active weight-space track remains primary.

[X567 transactional publication fence](../runs/X567-dev-001/README.md)
brings the compiled-head path closer to W3: numerical verification occurs
before the lock and scope/epoch/depth/transform are reread at local commit.
Four stale writes prevented and four actual exits recovered per replay.
Synthetic authority only; Rust/Lean correspondence and real text semantics
are still separate obligations. Preserve immutable historical receipts.

[X568 source-admitted identifier specialist](../runs/X568-dev-001/README.md)
integrates genuine SPDX release blobs with a derived recurrent bank and
transactional current/historical receipts. Source/revision checking is
useful independent of computation choice; direct dictionary wins CPU.
No natural-language or economic adoption.

[X570](../runs/X570-dev-001/README.md) combines a fixed recurrent pointer
transducer with independently checked local source-addressed patch steps.
Both sources required explicit row-level duplicate quarantine after X569
strict admission aborted. Forty-two public eligible cases, exact source
labels and 281 corruption holds. Next durable source-address revision
workflow; microbenchmark order confounds mean no performance adoption.

[X571 source-addressed batch checkpoints](../runs/X571-dev-001/README.md)
connects the X570 compiled proposer to a transactional local worker.
Staged partial failure does not publish; working and ready stale
jobs held, 29 source-correct settlements, four abrupt exits per arm
per replay. No fresh language, authority or economic adoption.
