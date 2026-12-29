# Tortoise: evidence graph and multi-agent memory

Reviewed 2026-12-29 at [server 0.2.1, commit 955f50a](https://github.com/daniel-ospina/tortoise/tree/955f50aaf8f7c17a6b5b9d08e7a222f4e9635d19). Maintainer-supplied resource. Read-only review of README, ontology, capacity and durability docs, evidence propagation, credibility and lifecycle code, authorization and idempotency seam. No installation, service calls, private-data transfer or independent benchmark execution.

## What it contributes

Tortoise is close to the persistent world-state and memory layer in our compound system. It distinguishes identity (Subject), stateful thing (Object), assertion (Point), occurrence (Event), and source evidence (Source). SKOS kinds and topics are hierarchical; expansion packs define vocabularies. Semantic relations coexist with epistemic support/refutation/coherence edges and episodic records. Procedural knowledge can be stored and retrieved, but storing a procedure is not executing or verifying it.

- **Belief:** Beta priors and expectation-propagation factors over support/refutation, damped iterations, numerical quadrature, bounded neighborhoods and explicit truncation/refusal. Source credibility uses tier priors, recency and log-scale aggregation. Structurally linked copies are clustered as one effective evidence group; suspected unlinked overlap is disclosed. This is a valuable distinction from counting independent votes from agents that read the same original.
- **Correction:** lifecycle status and retraction remove obsolete contributions; semantic edges may carry, drop or pend during revision. Relevance modifiers change the bearing of an edge, not the truth of the claim. Source and belief confidence must remain separate from actual authority.
- **Durability:** FalkorDB server plus persistent volume and off-box backup are the declared durability boundary. JSONL journals reconstruct projections but are incomplete and non-atomic with graph writes. The durability document explicitly lists unjournaled paths and replay defects; ordinary graph reads cannot promise historical byte-perfect recovery. Embeddings should be stored with model/revision/text hash rather than silently recomputed on replay.
- **Runtime:** local embedded FalkorDBLite is single-writer only, while a daemon with FalkorDB sidecar supports concurrent writers. HTTP/MCP and REST expose scoped graph APIs and a separately licensed thin client. Read-only code review found explicit role permissions, optional keyed write idempotency, and unknown-outcome refusal. In the reviewed primitive the fingerprint binds organization, graph, operation and key, not payload digest; blank-key calls bypass the ledger. This is not proof that all callers bind payload or enforce atomic external effects. Keep X444 authorization and provider receipt/fencing checks independent.

## What is actually measured (author's capacity report)

[Capacity report](https://github.com/daniel-ospina/tortoise/blob/955f50aaf8f7c17a6b5b9d08e7a222f4e9635d19/docs/capacity.md) §§2,5–8:

- 5 simultaneous writer processes × 10 Points = 50 writes with no duplicates/loss on live sidecar; integration-test floor, not general crash/retry proof.
- 533-Point embedded 12-query stub-reader path p50 80 ms / p95 108 ms (no model time). Contended laptop p95 345–460 ms across embedder runs, versus 418–464 with MiniLM control. No deployed 1k/10k/100k scale curve.
- 5,000-element footprint probe: dressed keyword Point ~354 B, dressed IMPL 210 B, EP edge 259 B, 384d embedding ~1.50 KB plus derived 0.55 KB index share. Not total RAM measurement.
- 23,353-node/160,000-edge fixture, FalkorDB 4.20.6: indexed two-hop 30-id bridge 1.15s→.009s, operator selection 1.507→.098s with same result. Belief computation caps 200 new claims per frontier and a separate 200-operator ranking cap. Dream window of 5,000 claims timed out on 5,001 synthetic graph; windows ≤2,000 completed. Full mode has explicit operator cap and unavailable/incomplete results. Not a confidence/calibration or end-to-end task-quality test.

## License and trust boundaries

[License](https://github.com/daniel-ospina/tortoise/blob/955f50aaf8f7c17a6b5b9d08e7a222f4e9635d19/LICENSE) is BSL-1.1, **not an open-source license** at this revision. It allows nonproduction use; additional grant covers internal production below the stated US$5M revenue threshold, not hosted resale. Four-year conversion to MPL-2.0; client Apache-2.0. The authors state the epistemic layer and propagation mechanism are patent pending. Do not copy server code into a permissively licensed runtime or assume commercial deployment permission. Treat as comparative research, and assess license separately before adoption. No claims of patent validity or legal clearance.

Confidence is model output computed from declared graph structure, not a proof of a fact. Exact known state, provenance/source-revision checks, source independence and actual outcome scoring remain essential. Convergence near a partial graph boundary can be refused, and distant boundary flagged; neither guarantees semantic truth. Duplicate copied claims, conflicting timestamps, missing graph edges, misclassified entity/sources, source revocation and cyclic relationships can still mislead. A belief score is never an action permission. External evidence, exact decision records and executable contracts must have distinct authority.

## Integration into our work

Related to [hierarchical memory](hierarchical-memory.md), [symbolic world models](world-models.md), [Rulings](rulings-decision-ledger.md), [verified compound AI](verified-compound-ai-spec.md) and [Arbor](callosum-arbor-review.md).

My preferred architecture keeps the exact event/decision/authority layer in the Rust runtime. Add a replaceable read-only epistemic ranking adapter for candidate hypotheses and uncertainties; compile only independently established typed procedures into exact code or recurrent weights. Keep the model's observations and their source identities separate from the actual underlying event. Where effects are proposed, the verified guard receives the authoritative revision and receipt, never a confidence score alone.

Future experiment, after current WSP family expansion and learned observer work: construct a fresh timestamped text/structured-source corpus with duplicate carrier documents, retracted facts, genuine independent corroboration, contradictory current/historical claims, missing edges and irrelevant evidence. Compare exact revision state plus lexical retrieval, graph neighborhood retrieval with provenance, and optional graph belief ranking. Score accepted correct answers, calibrated abstention per subgroup, false release, duplicate-copy sensitivity, full write+query+repair cost, crash recovery, and independently verified historical reconstruction. Distinguish exact graph state from probabilistic ranking. Test incomplete neighborhood, contradictory model extraction and stale authority. No requirement to run the vendor engine yet, no paid compute and no changed priorities.

## Source fingerprints

SHA-256: README a9bb9e18f573940677d27e93f2ac5c31be7665fbf5cfdc48e8ac03c5e4efbc3e; LICENSE 71087a7f79303a6e8928af87e96f70f764c43d097867f9c9aedebe721df98074; ontology 1429499175dd2015be3df19fbb9fa7255180ce1dc30b8ae1fbd6bf577dd317e5; capacity 36f2364d3abb0d385e4cfbd0e2480ecdedee4383f248a56eeaed7f8a5e35d597; ep.py 8662774bafb65330af899dc6c72d84f918264cdd7a7d6fcb25a0e08e4b99e4cf; source_credibility.py 0622e42ea89167ad1da35a6634dae94f83ef50b2f50e39c6827f0ca9e2b994ca; live.py 195becb7671426f43c0ab9354740e134ca90f4d3b65675cdd38aed0aa4519ce7.
