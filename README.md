# ai-techniques

A research observatory and experiment backlog for building capable, dependable AI under tight resource constraints. The central target is a system approaching 20 W of average operating power **while doing useful work**, not merely a low-power language model.

## Research charter

Treat architectures as composable hypotheses: compare dense attention, state-space and recurrent models, sparse experts, native low-bit models, neuromorphic computation, symbolic planning, retrieval, deterministic tools, specialist routing and persistent workflows. No architecture is the presumed winner.

The [research questions](data/questions.jsonl) cover energy, architecture, memory, critical and creative thinking, continual learning, long-running work, world models, initiative, trust, resilience and self-improvement. Perfect memory is a target with separate tests for record integrity, retrieval, temporal updates, abstention, access and deletion. Literal guaranteed perfect recall is not assumed.

## Start here

**New contributor or agent?** Read [AGENTS.md](AGENTS.md) first. Then consult the [research charter](docs/charter.md), [current state and prioritized next work](docs/status.md), [contribution guide](CONTRIBUTING.md) and [experiment protocol](docs/experiment-protocol.md). These documents are designed to let any authorized contributor resume without chat history.

- [Papers](data/papers.jsonl): 20 original research sources, including foundational and more recent work.
- [Techniques](data/techniques.jsonl): 20 reusable mechanisms, with inputs and outputs.
- [Results](data/results.jsonl): 20 source-reported observations, not independent reproductions.
- [Limitations](data/limitations.jsonl) and [artifacts](data/artifacts.jsonl): scope, reproducibility leads and source links.
- [Architectures](data/architectures.jsonl): components plus 3 untested system compositions.
- [Relationships](data/relationships.jsonl): 14 explicitly labeled hypotheses about how techniques combine.
- [Experiments](data/experiments.jsonl): 7 comparisons: 6 planned, 1 completed development smoke test.
- [Discoveries](data/discoveries.jsonl): search history and screening decisions.
- [Runs](data/runs.jsonl): one recorded X07 development smoke test, not an independent replication.

Read [the record contract](docs/record-contract.md), [the research ingestion workflow](docs/ingestion.md), and [the experiment roadmap](docs/roadmap.md).

## Validate the ledger

From the repository root with Python 3.10+ (no third-party dependencies):

```sh
python3 tools/validate_corpus.py
python3 -m unittest discover -s tests -v
```

The validator checks structure, IDs, reference types, selected provenance fields and run/experiment consistency. It does not certify scientific accuracy or reproduce source claims.

## Status

Seed collection, 2026-12-24. The initial 18 sources were retrieved from original arXiv because alphaXiv access was unavailable. After account connection, alphaXiv MCP was tested successfully: 15 discovery hits, two PDFs inspected and added, and implementation lookup completed for both. A paper screened only at abstract level is marked accordingly. Exact paper version is null if not verified. Artifact links do not imply inspected code or reproduction. No independent held-out experiments have run; X07's development smoke test is recorded, no system has achieved the 20 W target, and no cross-paper leaderboard is warranted.

Power measurements are deferred at the maintainer's direction (2026-12-24); the near-term focus is capability and independently checkable experiments, while the 20 W target remains open. The next step is the [memory proving ground](docs/memory-proving-ground.md), then stronger comparisons on held-out tasks. Add full evidence and contrary results before drawing architectural conclusions.
