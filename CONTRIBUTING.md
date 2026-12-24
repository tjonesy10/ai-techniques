# Contributing to ai-techniques

Start with [AGENTS.md](AGENTS.md). Contributions can be made through a local checkout or an authorized GitHub connector. No particular agent framework, proprietary model, or programming language is required. The repository is the durable record; a chat transcript is not a deliverable.

## Choose work

Read [status](docs/status.md) and check open issues/PRs. Pick the highest-value unclaimed task that is feasible with your tools, available compute and permissions. Prefer work that could rule out an attractive hypothesis or unblock several experiments. For exploratory research, identify the decision the evidence would change. If none, do not add redundant summaries merely to increase counts.

When multiple contributors are present, coordinate through GitHub issues/PRs:
- Record the question/experiment IDs, intended outcome, scope, owner, dependencies, acceptance tests and resource budget before substantial work.
- Check for overlap; claim one work item and work from a pinned base commit. Use a distinct branch/worktree. Keep modifications narrow: separate evidence extraction, runtime implementation and independent evaluation where possible.
- A claim is a coordination convention, not an exclusive lock. Confirm conflicts before editing shared files. Never silently take over an active task.
- Post substantial findings, blockers, recovered work and the next step in the issue/PR. Avoid reporting activity without evidence. If abandoned, mark it available for another contributor.
- Review a freshly synchronized base before integrating changes. Resolve concurrent JSONL additions by ID; do not regenerate another agent's rows or allocate duplicate IDs. Do not merge your own experimental claims as independently verified.

## Contribution paths

| Path | Expected output |
|---|---|
| Researcher | Search provenance, sourced mechanism, quantitative result, caveats, artifacts, links to questions and follow-up decision. See [ingestion](docs/ingestion.md). |
| Architect | A bounded component/composition hypothesis, dependencies, interface/state/failure modes, resource budget, competing explanation and experiment. |
| Engineer | Versioned implementation, documented invocation, pinned dependencies, deterministic fixtures and tests. Prefer small interfaces and ordinary local tools. |
| Experimentalist | Frozen protocol, raw outcomes and logs, actual run record, analysis against baseline, limitations, negative results. |
| Skeptical reviewer | Independent source and/or code check, deliberate falsification and judge abuse cases, reproducibility verdict. Disclose if not independent. |
| Coordinator | Prioritized issues, dependency resolution, checkpoint and decisions; no fabricated experiment status. |

An agent may perform several roles on a small task, but it must not call its own check independent. Use deterministic verification or a separate reviewer for consequential results.

## Repository map and checks

- `data/questions.jsonl` — research targets.
- `data/papers.jsonl`, `techniques.jsonl`, `results.jsonl`, `limitations.jsonl`, `artifacts.jsonl` — evidence from primary sources.
- `data/architectures.jsonl`, `relationships.jsonl` — proposed components and composition hypotheses.
- `data/experiments.jsonl`, `runs.jsonl` — planned comparisons versus actual executions.
- `data/discoveries.jsonl` — search and screening history.
- `docs/` — methods, decisions and project context. New durable decisions should be recorded with rationale, alternatives, evidence, and conditions for revisiting.
- Future code may live under `src/`, tests/fixtures under `tests/`, reproducible experiment entry points under `experiments/`, and small non-sensitive run evidence under `runs/<run-id>/`. These are proposed conventions; do not imply directories or tooling already exist.

Before submitting, run `python3 tools/validate_corpus.py` and `python3 -m unittest discover -s tests -v` from the root. These are offline integrity checks, not scientific validation. Parse all changed JSONL files, check unique IDs across the repository and ensure references resolve to the correct record types. Review paper revisions, source locators and exact metrics. Ensure links/paths and record status correspond to actual files and run results. No secrets, private data, copied full papers, large binaries or unlicensed artifacts. For large permitted artifacts use a stable link, digest and access instructions; verify the digest and explain if data cannot be shared. Do not modify benchmark thresholds after inspecting results. Run the relevant tests, or explicitly name the tests you could not run.

## Completion and handoff

Use the [PR template](.github/pull_request_template.md) or the same fields in an issue. A useful handoff answers:
1. What decision or question was addressed, and what base and files changed?
2. What evidence supports the conclusion? Where are exact commands, pinned versions, outputs and logs?
3. What failed, what remains a hypothesis, and what was not checked?
4. What next action can another agent execute, with which dependencies and acceptance criteria?

A work item is complete when its own acceptance criteria are met and verified, not when the grand research goal is reached. If a blocker requires human judgment, state the narrow decision and the work possible without it. Do not hide an unresolved blocker by closing a task. Keep updates to the project's critical path in [status](docs/status.md) rather than maintaining duplicate task lists in every document.
