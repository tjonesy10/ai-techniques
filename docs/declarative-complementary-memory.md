# Declarative views, complementary memory and learning from experience

Three primary-source reviews following the 2026-12-27 06:30 UTC alphaXiv scan. They address different parts of the lab's problem: recovering facts over long text histories, cheaply updating the representation, and learning how to use memory. The numbers below are author-reported, not our reproductions.

## Episode + relation memory

[Gupta et al., v1, Oct 29](https://arxiv.org/abs/2610.39790v1), Sections 3–7, Tables 1–6 and Appendices B–D. A session-level LLM creates timestamped episode summaries and entity–relation–object tuples with timestamp and source description. Two independently searched flat vector indexes avoid graph traversal overhead. Retrieve 10 episode and 20 tuple records (the authors report a rough length tradeoff, not equal tokens by construction). Offline UMAP/HDBSCAN clustering and LLM merge/deletion are separate operations.

- LoCoMo 1,540 questions: GPT-4.1-mini hybrid LLM judge 90.2% vs episode-only 87.1%, tuple-only 83.7%, full context 91.3%. GPT-4o-mini hybrid 83.5% vs episode-only 77.6%, tuple-only 73.0%, full context 79.0%; temporal improves 82.0→88.8 vs strongest single component. Qwen3-8B hybrid 76.2% (Table 4).
- LongMemEval-S, 500 questions: GPT-4.1-mini hybrid 85.5 vs Nemori 74.6 and full context 65.6; temporal 85.8 vs 72.2, multisession 80.1 vs 55.6. Preference score is 50.0 vs Nemori 86.7: not universal superiority. LoCoMo GPT-4o-mini average query tokens 2,738 vs 21,788 full context, close to Nemori 2,745. Curator/consolidator and total lifetime costs not supplied by these query counts.
- Consolidation at minimum cluster size 10 removes 16.3% records, changes 90.2→89.2 judge score; min size 2 removes 30.9% but falls to 87.6. Other models and categories vary; e.g. gpt-4o-mini consolidation lowers overall 83.5→82.3, multi-hop 81.3→76.4. F1 can favor different methods from LLM judge. Baselines partly taken from earlier study. Source text in tuples isn't an immutable source coordinate; proposed discarding superseded facts can break as-of questions. Keep event time separate from assertion time and retain exact source.

## Memory as incrementally maintained views

[Lu, Xu and Lo, v1](https://www.alphaxiv.org/abs/2612.declarative-agent-memory-maintenance), Sections 2–5, Table 2. AlphaXiv discovery lists first publication Oct 6; nonnumeric alphaXiv ID, not an arXiv ID. Raw interactions are the base table; semantic extraction, grouping and aggregation produce materialized views. Classify aggregation as compressible (summary sufficient), state-composable (retain auxiliary facts not shown in result), or holistic (historical recomputation). Semantic LLM output is non-deterministic, so exact incremental equality is not assumed; measure fidelity against original events and downstream task scores. Insert-trigger semantics for prospective reminders and scoped forgetting are research proposals, not tested guarantees.

Prototype built on LOTUS, uses BGE-M3 blocking, fusion and batching. One LoCoMo conversation (419 messages, 198 probes), DeepSeek-V4.1-Flash throughout, answerable token F1 and refusal criterion, not the same as preceding LLM judge. Table 2:

| System | Native → optimized seconds per inserted message | Native → optimized maintenance tokens/message | Native → optimized LoCoMo score (%) |
|---|---:|---:|---:|
| ClawCode (clean-room reimplementation, not commercial Claude Code) | 35.61→1.08 | 186,515→3,167 | 27.68→35.93 |
| Mem0 | 1.65→0.87 | 8,707→6,390 | 46.04→54.60 |
| Zep | 4.41→5.71 | 8,285→8,175 | 44.50→51.46 |

Unoptimized declarative Zep is 394.44s/message and 1,269,447 tokens/message; optimization is essential and Zep native is faster. View definitions are fewer lines than native code but do not account for reusable engine implementation and its costs. One conversation, no longitudinal deletion/access-boundary guarantees. Exact truth and side effects require independent authority, not semantic triggers alone. The paper's forgetting support only works with particular aggregate definitions; inserting a forgetting instruction is not deletion of raw data or derivatives. No autonomous external actions based solely on unverified inference.

## Two-timescale experience learning

[Bi et al., HaMo v1, Oct 26](https://arxiv.org/abs/2610.34724v1), Sections 3–5, Figures 3–8, Appendices A/B. Distill expert trajectories into task, initial observation and strategy outline cards, retain source links. In each stage, build leave-one-out top-three card-neighbor sets and greedily select complementary reverse-neighborhood coverage; knee of coverage curve selects anchor trajectories. Replay historical trajectories with anchors to update one LoRA adapter via experience-conditioned behavior cloning; test retrieval uses only current goal/initial state; no solution-label input. The persistent store and model evolve at different speeds. Optional card release disabled in all experiments.

- Qwen3-8B ScienceWorld four-stage mean progress 52.22 vs frozen 37.55 and harness-only 38.34; stage one 38.13→final 60.49. Qwen3-14B mean 53.09 vs 40.65 harness-only.
- ScienceWorld→ALFWorld→WebShop final 52.43/66.79/59.64. ScienceWorld model-only falls 53.98→24.57 vs HaMo 52.43→52.43; model-only final ALFWorld 69.34 beats HaMo 66.79. These are different environment scoring semantics (progress/success/partial reward), not pooled accuracy. Sequence-dependent forgetting remains. Model-only excludes both harness and replay, so ablation cannot isolate each component's gain.
- NVIDIA A800 80GB; one frozen backbone, rank16 alpha32 adapter, three epochs/stage, LR 2e-4, 50 interaction turns, temp .7. No runtime, training tokens, dollar/energy cost from the reviewed excerpts; not a measured local affordability claim. Anchors selected using complete expert cards during training, not inference; compare matched supervision and replay budget in future. Never treat an attempted tool click as verified state, even when outcome reward is high.

## Experiment decision

X384 established size-aware retrieval on whole conversations but 0/62 complete annotated ordering sets, 0/58 summarization, and ambiguous duplicate coordinates. The complementary memory paper suggests source-aligned typed events/relations can supply the missing structural signal; the declarative paper suggests maintain these as projections of an immutable scoped event log, with typed auxiliary state and deterministic replay. For exact corrections and as-of answers, do not delete old observations because they contradict the current projection. Keep authorized erasure separate from logical revision, and propagate to indices, summaries and backups when genuinely required.

Next: use a fresh permitted external textual temporal-reasoning corpus (or explicitly labeled controlled fixture if licensing/source fails). Compare: flat retrieval, size-aware retrieval under **actual serialized** cap, event projection + raw evidence, and exact source replay. Freeze budget, held-out source, event-time/observation-time semantics, and independent evaluator first. Count correct source-backed event orders and valid as-of conclusions, false links, stale releases, update/rollback/recovery cost, and actual context bytes. Include ambiguously dated and contradicted observations; test full recomputation against incremental views. If event extraction is imperfect, a cheap exact state engine is not a guarantee of semantic correctness. Only then use Dory/Inkling to infer typed event proposals or answer from checked evidence. HaMo motivates separate subsequent experiments: matched replay-only, selection-only, external-only, and joint adapter conditioning, with independently checked old-task retention; avoid LoRA training until appropriate free compute is available.
