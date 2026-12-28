# Information retrieval 2026: implications for the text-first lab

2026-12-28. [Sumit Kumar's annual survey](https://recsys.substack.com/p/information-retrieval-in-2026-the) covers 597 papers selected by the newsletter. Read the publicly accessible overview and first deep dive only; rest requires subscription. Selection and readership statistics are not systematic field-wide estimates. Use this as a discovery index, not primary evidence.

## Priority research agenda

1. **Outcome-directed retrieval**: keep BM25 as the cheap control; add exact source IDs, revision/scope constraints, lightweight dense/sparse retrieval, and optional late-interaction reranking only when independently measured helpful. Move from query similarity to evidence utility: does the retrieved evidence improve the final verified task? Evaluate conflicting revisions and missing evidence at fixed retrieval budgets. This directly addresses X427's candidate pool failure and X113–X114's separation of recall and interpretation.
2. **Decision rather than language generation**: frequent choices (which passage, sufficient evidence, next action) need a calibrated typed readout with escalation, not repeated long text outputs. Preserve deterministic eligibility and exact provenance checks; a fast classifier cannot authorize effects.
3. **Memory/index lifecycle**: compare a short working context with external durable evidence and precomputed/invalidated indexes; measure ingestion and revision cost as well as query time. Avoid treating more elaborate agent loops or graph indexes as default improvements.
4. **Learned IDs for recommendation**: investigate short codebooks and parallel code prediction separately for catalog candidate generation, never substitute them for exact identity or permission boundaries. Behavioral signals require separately licensed data and temporal splits; a recommendation result is not a memory theorem.
5. **Representation reuse**: compare shared encoder, cross-encoder distillation, sparse postings and late interaction via actual retrieval/cost reliability. Compare against flat search and exact indexes; no requirement to use embeddings for every task.

## Primary paper leads examined

- [SearchJev v3](https://arxiv.org/html/2610.05107v3), sections 4–5, tables 3–4 and appendices B/D. Schema-conditioned classification replaces short AR decisions; on 100 BrowseComp-Plus questions, one run/question, the same Qwen3.5-27B reasoner and BM25, author-reported baseline 45/100 correct, median active time 4080 s; 0.8B decision system 46/100 at 868 s; 4B 54/100 at 1102 s. The tiny model's sufficiency AR substitution fell to 16/100. Final verification reports support probability but does not correct answers. LLM-judged, small single-run sample, partial synthetic labels; no transfer claim. [Code/benchmark](https://github.com/EvoScientist/SearchJev); confirm license and immutable revision before use. Most relevant to the lab's cheap proposal + exact gate + escalation architecture.
- [The Case Against Generation for Retrieval v2](https://arxiv.org/abs/2607.25346v2), abstract reviewed: two-tower retrieval using LLM representations, shared encoder, distillation from cross-encoder, latent user reasoning. Recommender-specific public and internal evaluations; full tables not yet audited. Do not generalize to agent memory.
- [Agentic-R](https://arxiv.org/abs/2601.11888v1), abstract reviewed: retriever training combines local relevance and end-answer correctness, iterates search-agent and retriever training. Investigate whether final outcome labels improve retrieval on held-out text tasks and whether gains survive agent/model changes; not established here.

## Next independent experiment

Use revisioned source records and a fresh external QA/text action cohort, pin all datasets and candidate lists, and compare lexical only, lexical + typed admissibility, lexical + small relevance ranker and a calibrated evidence-sufficiency head with escalation. Freeze retrieval count and total CPU budget; score complete correct evidence, independently verified final answer, false acceptance under contradictory/missing evidence, unnecessary escalations, ingestion/update time, and CPU seconds per accepted correct result. Test candidate coverage before expensive neural selection. This is a proposed experiment, not a reported result.

Keep research scans and resources as discovery inputs rather than a replacement for direct primary paper reading and reproducible runs. Text and code first; no paid compute or power measurements.
