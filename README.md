# ai-techniques

An agent-run research lab for capable, dependable AI under tight compute and power budgets. The long-range target is useful work approaching **20 W average whole-system operating power**. Until wall-power measurement is reopened, the lab records quality, accepted outcomes, time, memory and cost where they were actually measured, and leaves energy unknown.

This repository is the durable record: JSONL ledgers in `data/`, protocols in `docs/`, implementations in `src/` and `runtime/`, and run evidence in `runs/`. Chat history is not a deliverable.

## What this lab is doing

Text, code and structured tool-mediated work are the primary workloads. [World models](docs/world-models.md), [embeddings](docs/embeddings.md), and [sparse autoencoders](docs/sparse-autoencoders.md) are research tracks, with multimodal tasks secondary.

Architectures are treated as composable hypotheses. Dense attention, state-space and recurrent models, sparse experts, low-bit models, symbolic planning, retrieval, deterministic tools, specialist routing and persistent workflows are compared against the simplest credible alternative. No architecture is the presumed winner.

The [research questions](data/questions.jsonl) cover energy, architecture, memory, critical and creative thinking, continual learning, long-running work, world models, initiative, trust, resilience and self-improvement. [Relational and tabular foundation models](docs/relational-tabular-foundation-models.md) are a core structured-data research track; compare their predictive value and efficiency with exact relational and language-based approaches. Perfect memory is a target with separate tests for record integrity, retrieval, temporal updates, abstention, access and deletion.

Current ledger counts are generated from the JSONL files. See [docs/findings.md](docs/findings.md), or run:

```sh
python3 tools/build_findings.py --summary
```

Do not maintain a second count here. The command above and the [generated scoreboard](docs/findings.md) report the current ledgers.

## What we have learned so far

The [findings scoreboard](docs/findings.md) lists every experiment with its baseline, candidate, verdict, recorded cost or latency, and links to the run and protocol. Notable results, including negatives:

- Exact or checked methods often beat a small local model on formal tasks. X16: deterministic memory 32/32 vs Qwen2.5-0.5B at most 8/32. X36: guarded model proposals added no exact utility on the registered grammar.
- Cheap specialists can look strong in-domain and fail under transfer. X51: MAWPS-trained SVAMP specialists fell to 38–42% accepted accuracy; a lexical baseline beat the forced models.
- Extra search or a learned proposer is not automatically cheaper. X49: masked-diffusion proposals were 0/16 valid and the hybrid path was 20.9x slower than exact lexical scan. X58: exact A-star was about 70x faster than the learned grid heuristic.
- Fixed ARC program banks remain far from useful coverage. X70: 0/120 on a public ARC evaluation slice, zero supported candidates. X73: 1/120 on a disjoint slice; X72 training gains did not transfer.
- Some routing and cascade ideas do survive a frozen public test. X18 CLINC150 and X53 AG News cascades are recorded as bounded specialist results, not authorization or general-agent claims. Replication audits X84–X87 reproduced the X53, X61, X67 and X31 integer results. X83 matched X18 counts but found publisher-split utterance overlaps, so that replication is partial.
- Local CPU efficiency: X79 GGUF Q8_0 and Q4_K_M stayed within 1.05× FP16 WikiText perplexity and reduced model bytes; Q8_0 was fastest on this VM. X78 speculative decoding matched greedy outputs and was slower. Wall energy remains unknown.
- Durability and verification harnesses have local positive results on synthetic fixtures (X08, X11, X14, X21). Those are cooperating local systems, not production exactly-once or 20 W evidence.
- X80 retrospective off-policy evaluation on X55 receipts: doubly robust estimates reduced RMSE versus IPS under positive support, but a direct model was best for one target, and zero overlap required abstention. This is not a new holdout or an authorization result.

### Current engineering conclusions

These are the most relevant experiments for putting the pieces together. Each measures a specific workload, not general intelligence.

| Design decision | Strongest bounded evidence | What is still missing |
|---|---|---|
| Keep a lossless, versioned record beneath neural memory. | [X117](runs/X117-dev-001/README.md): after repeated edits/rollback, exact archive retained 256/256 untouched facts; coupled neural memory retained 1/256. [X124](runs/X124-heldout-001/README.md): predicate-aware invalidation handled thousands of changing rules with 78.52% less reevaluation. | Accurate interpretation and recall of changing open-ended text; deletion and access control across all caches. |
| Give the agent an explicit world state, durable actions and verifiable receipts. | [X215](runs/X215-heldout-001/README.md): exact vendor-policy decisions from controlled template text. [X229](runs/X229-heldout-001/README.md): 17,457 canonical receipts and 14,534 planned intents matched independent reference over two fresh 84-business-day synthetic histories. | Transfer to uncontrolled language, new policy families, independent real service effects and genuine human review. The histories are simulated. |
| Evaluate specialist modules and the router separately. | [X300](runs/X300-heldout-001/README.md): three actual released weight-space-programmed neural modules composed correctly on 48 typed examples; final-only scoring missed 42/144 injected faults. Independent intermediate checks caught all 144. | Classical pipeline was roughly 196 times faster than neural forward on these tiny typed tasks. Neural modules must earn their place; text routing and candidate generation are unsolved. |
| Use cheap rules before costly model inference, not after. | [X307](runs/X307-dev-001/README.md): 19/24 correct, zero observed wrong, five held, executing 38 instead of 48 enhanced Dory forwards; 37.19 CPU seconds per correct release including model load/setup. | Gold/swap candidates were supplied. End-to-end argument generation does not inherit the same coverage or correctness. |
| Make missing candidates visible. | [X309](runs/X309-heldout-001/README.md): source-only literal candidate recall was 20/66 on live BFCL requests; 44/66 lacked at least one correct field value. [X310](runs/X310-dev-001/README.md): adding actual Dory JSON generation improved top-eight recall on 12 live development rows from 4 to 9, and 12 simple rows from 1 to 11. | Fresh-source transfer; source-backed value verification, current intent, clarification and independent semantic checks. |
| Treat actual runtime as part of architecture. | [X271](runs/X271-dev-001/README.md): Dory and Inkling ran through the same CPU harness, with different quality/cost tradeoffs. [X275](runs/X275-heldout-001/README.md): selective depth cut CPU against fixed four-loop Dory but did not beat one loop on CPU per correct. | Held-out quality across diverse long-running jobs, actual end-to-end resource use, and eventual whole-system watts. |

The working integration hypothesis is an [evidence-first compound architecture](docs/evidence-first-compound-architecture.md). It is not a claim that the complete system works. The immediate bottleneck is translating natural language to the right typed candidate and obtaining evidence for it, not adding more layers to an exact solver. The research priority is to measure how well this bridge generalizes, then reassemble the verified parts into a durable text-first agent.

No system has achieved the 20 W target. Wall-power measurement remains deferred. Public held-out slices are not secret tests. Source-reported paper numbers are not independent reproductions.

## Start here

**New contributor or agent?** Read [AGENTS.md](AGENTS.md), then the [research charter](docs/charter.md), [current state and next work](docs/status.md), [contribution guide](CONTRIBUTING.md) and [experiment protocol](docs/experiment-protocol.md).

## Folder map

| Path | Contents |
|---|---|
| `data/` | JSONL ledgers: questions, papers, techniques, results, limitations, artifacts, architectures, relationships, experiments, discoveries, runs |
| `docs/` | Charter, status, protocols, ingestion rules, findings scoreboard |
| `docs/status.md` | Short current state, next priorities, open decisions |
| `docs/status-log.md` | Previous reverse-chronological status history |
| `docs/findings.md` | Generated experiment scoreboard |
| `docs/frontier.md` | Generated quality-versus-cost frontier |
| `site/` | Generated static lab site |
| `GOALS.md` | Measurable gates, non-goals and stop condition |
| `src/`, `runtime/` | Local implementations used by experiments |
| `benchmarks/` | Frozen fixtures, evaluators and verifiers |
| `runs/` | Per-run evidence, reports and restore scripts |
| `tools/` | Validators, findings builder, asset helpers |
| `tests/` | Offline unit tests |
| `resources/` | Pinned external dataset registry |

Read [the record contract](docs/record-contract.md), [the research ingestion workflow](docs/ingestion.md), and [the experiment roadmap](docs/roadmap.md).

## Setup and checks

Python 3.10+ is required. Ledger validators and the findings/link checks use only the standard library.

```sh
python3 tools/validate_corpus.py
python3 tools/validate_resources.py
python3 tools/validate_prereg.py
python3 tools/build_findings.py --check
python3 tools/build_frontier.py --check
python3 tools/build_site.py --check
python3 tools/check_markdown_links.py
python3 -m unittest discover -s tests -v
```

The unit tests that exercise sparse specialists need the pinned extras:

```sh
python3 -m pip install -r requirements.txt
python3 tools/check_declared_imports.py
```

The declared-import check fails when repository Python imports a third-party package that is missing from `requirements.txt`. Optional extras that CI deliberately does not install are listed with reasons in `tools/declared_imports_ignore.txt`.

Without those extras, the heavy-dependency tests skip instead of failing import. Optional dataset-audit extras are in `requirements-optional.txt` and are not required for the default checks.

The validators check structure, IDs, reference types, selected provenance fields, technique vocabulary and run/experiment consistency. They do not certify scientific accuracy or reproduce source claims. CI runs the same offline checks and skips large dataset downloads.

## Status

See [docs/status.md](docs/status.md) for the current checkpoint, next priorities and open decisions. Historical bullets live in [docs/status-log.md](docs/status-log.md). Power measurements remain deferred; do not infer watts from tokens, price, TDP or chip telemetry.
