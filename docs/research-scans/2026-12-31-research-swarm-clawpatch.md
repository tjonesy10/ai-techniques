# Research Swarm and ClawPatch: controlled experimentation and repair

Maintainer shared the two repositories and [Vincent Koc's profile](https://github.com/vincentkoc) on December 31. This updates the earlier [project review](../vincent-koc-project-review.md); it does not duplicate the existing QwenGameBoy or ShellBench investigation. Read-only source review; no upstream packages installed, code executed, account credentials connected, or PRs opened.

## Autoresearch Swarm

[Pinned MIT source, c2a5de9](https://github.com/vincentkoc/autoresearch-swarm/tree/c2a5de90606a1ffd3474620cd5a45a7a895a228d).

- Campaign spec fixes metric, direction, workload, time/cost/trial limits and parallel capacity. Candidate lineage is distinct from trial identity (candidate, seed, fidelity) and each retry has its own attempt/lease. SQLite preserves failed/lost attempts and replays results on restart; a conflicting spec needs a new identifier. Documented extensions affect only absolute time/trial ceilings, not the underlying objective.
- Search context can exclude other arms and holdout observations. Bounded provenance retrieval and overlapping-recipe reservation reduce redundant proposals; these are admission and prompt controls, not isolation against malicious plugins or secret-bearing source artifacts.
- The proxy yardstick monitors rank correlation and inversions between cheap and full evaluation, periodically checking ground truth and checking new apparent leaders. Defaults include minimum five samples, 0.7 Spearman threshold and 0.25 inversion threshold. Those thresholds are configurable diagnostics, not guarantees; correlated outcomes or small samples can hide failures. Final held-out acceptance must remain independent.
- The optional diff verifier checks protected paths, forbidden patterns and optional dynamic-execution restrictions, with optional LLM promotion audit. The source shows configurable rather than universal enforcement. Neither a static pattern guard nor an LLM audit is a sandbox or proof that the score is genuine.
- README's CPU example repairs a broken query baseline (4/8) to 8/8 before comparing indexing speed. Its synthetic multi-model dashboard is illustrative, not evidence of model capability or swarm advantage. Worker elapsed time is only part of campaign cost; proposal, queue, review, setup and unsuccessful attempts must be counted separately.

## ClawPatch

[Pinned MIT source, a99dde6](https://github.com/openclaw/clawpatch/tree/a99dde6679985b288fdafaf28757d4a1b6b451ca).

- Deterministic mapping builds semantic review slices from manifests, package structure, routes, tests and nearby context across multiple languages including Rust and Python. Parallel bounded review uses per-feature locks, local persistent state, prompt manifests, strict result schemas and exact source citation checks. Diff-scoped selection reduces redundant review but can miss indirect dependencies; retain impact and full regression checks.
- Source validation partitions malformed evidence from valid findings; optional registry-based disconfirmation can filter some claims. A matching line/quote only establishes provenance, not the existence or severity of a bug. Change audit fingerprints changed file content and metadata, not just filenames.
- Explicit finding-directed repair runs configured formatter, feature tests, typecheck, lint and tests. Deduplication and bounded timeouts are useful, but test coverage and configured commands remain the operator's responsibility. A subsequent provider judgment is not an independent executable reproduction.
- Read-only review safeguards depend on the provider/runtime: its own safety guide warns that agents exceeding ACP permission boundaries may not be constrained. The recorded patch-to-PR path is a separate publishing command; the project does not merge PRs or roll back edits. Do not allow unsupervised external publishing, broad permissions or remote code transfer.

## One combined experimental design (proposal only)

Use Swarm's campaign/attempt identity and ClawPatch's feature/finding/repair separation alongside [OpenClaw Gym's episode contract](2026-12-31-openclaw-gym.md). The resulting research worker could produce candidates from multiple proposers, perform inexpensive checks, independently reproduce a failure or improvement, and issue a source-bound settlement receipt before promotion. Every candidate must remain attributable to the original revision.

First prototype with our existing read-only local report or symbolic computation workload, original inert candidate implementations and a deliberately misleading proxy. Freeze candidate sets/seeds and independent test cases before running; compare one sequential deterministic baseline, parallel isolated proposals without shared feedback, and parallel proposals with scoped feedback and proxy checks. Track accepted correct outcomes per total CPU-second, wall time, full attempt cost, duplicate trials, holdout contamination, wrong promotion, lost-attempt recovery and reviewer minutes. Include delayed/stale receipts and unauthorized evaluator-edit controls. Require zero false acceptance on these controls. Do not permit evaluator edits, auto-merge or paid provider runs. Only test actual third-party integration once a pinned dependency and isolated execution environment have been qualified; then compare against our existing simple SQLite/ledger approach before adopting either project.

The profile links QwenGameBoy, already reviewed at a prior immutable revision, and additional leads such as Blood Anything (behavior-equivalence testing) and Solved Conjectures (Lean proof catalog). These are leads, not new verified experiments. The earlier review already includes the compiled CPU result; the important distinction remains compiled transitions versus learned dynamics and competitive cost. The current X595 fresh source-isolated causal qualification stays on the critical path.

## Source receipts

SHA-256 of files retrieved from the pinned revisions on December 31:

### Autoresearch Swarm

```text
1adcd4a97578127395233ad2b0f8a5607b71241343956b5c7e88a22f909ad7a6  README.md
021abf1cacb291c2b0be92ab078d6c336f859f1bec9a3a3afbc039362971e31e  LICENSE
9559e2e2295595c2a5d00281a7c6c203e2cd069fbb3ccbba340e4fe6fc583d58  docs/design.md
a43719ba4a0a3df00b7f75c155ab69444d51d736537e6754a5265c1f836a7638  docs/operator-guide.md
8c8ff665dab7a17ed344310b40ae956602c8c0747a1b08394a3485858d241d85  docs/blind-coordination.md
f87dd0c0a8478e95418b6a600fa3fca6bdbc15267c3787e1bcc1281b464fdace  docs/scaling-swarms.md
f9eeb8ea2b4642e07b04b0523a2c8fc8d20c58f94371a9b93d3230fdf19c3fa5  docs/kernel-and-yardstick.md
f6528b71792cdd2aca02b5fbe8860fb32f67d59ed053a7389f9921e72f13e6a4  src/research_swarm/swarm/verifier.py
25ea4aec82ab5003cdf61616847efeb564e55af013b62ee9c6c4a7e827c6ed76  src/research_swarm/swarm/yardstick.py
```

### ClawPatch

```text
564b7cdbe5809a27eacb340d08aaee201984362aa45d85bdb5224242f02eceeb  README.md
6ae2daf92d73e912aef033d56ce374df997ae0ad1d88ca9ef76f0c11123aae27  LICENSE
ae9429f360e243dc4a97dd207c5220ec60f7a4ae60fe23cac4582ec3d76a1631  docs/feature-mapping.md
96f5d4ec9cdcc97c0024eb9bf302be4d31a895384392077cccd220ea754e8f54  docs/code-review.md
9c317c79692291158820e5e9bcdfff3d5269094ca22d0d555d7a6b489eed8438  docs/validation.md
c7d2c4de89c8abc1fa323e66a9baa5dedd954d578fb57d1bd518aa838e65fd8b  docs/patching.md
ce6f03e669f55863256b29088be28ddef86efded5457727936c0c06cf74e58d0  docs/safety.md
072c44cf663ca00abaea3a74014a1534aa7b6858102405293b1a5f1a8782ed23  src/change-audit.ts
9792897671ed70a2361dbe96b8c2d4af8bda5b4d7f6f076a3759c7482178fe0d  src/review-validation.ts
a6ec290994481e7d6e72c668823a447fb9cbe3de081b45761ce00a19af86ede2  src/validation.ts
```
