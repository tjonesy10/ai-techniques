# Agent factory feedback, efficient CI and portable orchestration

Four maintainer-supplied resources, reviewed January 1, 2027 UTC. These support Q07/Q10/Q12/Q13/Q14 and the verified compound runtime, not claims of proven autonomous software delivery.

## Separate sound advice from agreement

[Microsoft, When coding agents agree (December 28, 2026)](https://commandline.microsoft.com/software-factory-experiment-learning-loop-vs-conversation-loop/): on 67 merged PRs, agents accepted 78/132 ordinary comments and 27/73 deliberately useless ones (59.1% versus 37.0%; difference 22.1 percentage points, 95% interval 7.8–35.0). A separate reviewer adapted its written instructions between reviews. Against a frozen shadow on identical PR revisions across 11 codebases, its judge-assigned grade improved by 0.163 (interval 0.069–0.251). The judge excluded uncertain cases; the article does not establish defect-recall improvement, real cost savings or independent human confirmation of the judge. No replication.

**Lab proposal:** A review finding should bind a specific revision, code location, claimed violated invariant, independently reproducible counterexample or reason for uncertainty, and expected remedy. No-op and already-satisfied advice deserve a reasoned reject; preserve valid advice, holds and corrections. Never use acceptance frequency as a reward. Keep a frozen reviewer baseline. Evaluate revised guidance against identical previously unseen revisions using independently checked defects, matched placebo comments and verified post-repair outcomes. Report precision and recall including unknowns, wasted edits, false refusals, model effort and CPU per independently accepted repair. Keep the challenge set out of instruction updates.

## Keep required checks, eliminate avoidable work

[Vincent Koc, Making CI faster and 95% cheaper (updated December 30, 2026)](https://vincent.build/openclaw-ci-cost-reduction/): weekly runner-hours fell 158,546 to 21,395, jobs 1,482,257 to 301,413, and estimated sponsored compute value 95.5%. Workload changed; this is neither an equal-workload comparison nor realized cash savings. Main-repository commit volume also fell around 44%; improvement in PR-to-merge time is not established. One matched 240-file job was 41.7% cheaper but 16.5% slower, with a shared failure. Methods include contract-based test consolidation, staged checks, revision-based review reuse, dependency-aware selection, early cheap checks, safe setup caching and workload packing. No independent CI telemetry obtained.

Our exact current workflow inspection at 6509391b5788e5e5d7182e71117104d835292bc6 found:
- `.github/workflows/checks.yml` runs installation, seven integrity/freshness/link checks and full unittest discovery on every push and PR.
- `.github/workflows/pages.yml` repeats three generated-output freshness calls, then uploads the page artifact. Deployment has separate main/variable guards.
- `.github/workflows/hf-compute.yml` isolates request validation and guarded submission; do not change its billing, permission or single-flight controls.

First instrument equivalent check workloads with separate setup, queue and execution time. Measure overlap, failed/cancelled attempts and output identity; test whether an exact revision-bound receipt can safely avoid duplicated computation. Prefer conservative deterministic selection before learned test selection (see [X503 and X516 status history](../status.md)). Unknown imports, changed policy/fixtures, missing receipt or environment mismatch require broad checks. Do not remove tests or change branch protection based on the article. Before any rollout, inject stale generated artifacts, malformed ledger data, missing dependencies and known runtime regressions; ensure both current and proposed coverage detect them. No current reduction measured.

## Vstack: possible adapter, not a replacement for authority

[Pinned source](https://github.com/vincentkoc/vstack/tree/37f72b1cdffcfad1b6f13dd414af6ff7ab4cf662), MIT license confirmed. Read README, `scripts/vgoal_store.py` transaction/revision definitions, `skills/tune-ci/SKILL.md` and `skills/vbench/SKILL.md`; no code executed, no skills installed, no configuration synchronized. Semantic tiers decouple worker requirements from provider model IDs; author documents explicit/ambient/background modes, seven harness configurations, portable skills and SQLite goal queue. The store uses transactions, revision comparison, claim path-overlap rules and structured blocker state. These are useful implementation references, not proof of exactly-once external effects or safe model routing.

A minimal adapter could map worker claims and dead-end receipts to our existing verified runtime contracts; keep authorization, resource reservations and final independent acceptance outside the external queue. Compare against the local ordinary SQLite queue under overlapping claims, stale revisions, paused goals, restart and duplicate messages. Avoid installing a whole skill catalog or synchronizing personal configuration merely to test one mechanism. Tier labels do not certify capabilities: qualify each model on a frozen workload and account for full-system cost.

## Shared vocabulary

[AI Coding Dictionary, pinned revision](https://github.com/mattpocock/dictionary-of-ai-coding/tree/8a56b8ae80dd184f83a958e898516bff52653633): README and contents reviewed; educational resource for models, harnesses, sessions, tools, failures, handoffs, memory and work patterns. Useful to clarify terms in human/agent handoffs, not an authoritative architecture taxonomy. Its autoregressive/frozen-weight framing is too narrow for our diffusion, neural-memory and weight-space programming research. Link rather than reproduce entries; no reuse license established in this review.

Use distinct terms consistently: **model** (parameterized inference mechanism), **harness** (invocation and tools), **agent** (goal-directed policy plus harness and state), **worker receipt** (version-bound evidence), **review suggestion** (unverified proposal), **acceptance** (independently verified outcome), **authority** (separate executable permission). Agreement, confidence, successful compilation and test pass counts are not interchangeable with verified task success.

## Disposition

Record as practical engineering inputs. The fresh X605 source-only causal cohort remains the current experimental priority; then prioritize controlled function-preserving weight-space edits or a bounded review placebo/evidence experiment. No live installation, paid compute, policy modification or replication.
