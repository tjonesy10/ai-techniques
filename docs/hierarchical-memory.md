# Hierarchical memory: external, neural and procedural

Maintainer-provided research direction, 2026-12-26 UTC. Q18 is a core memory architecture question alongside Q03 (retention/recall), Q06 (continual learning), Q08 (world models), Q13 (efficiency), and Q14 (cost). Prioritize text, code, structured state and long-horizon work. This map is a research agenda, not a statement that the cited systems solve memory or are production-ready.

## Five complementary paradigms

| Paradigm | Mechanism families to examine | Compare against |
|---|---|---|
| OS-inspired virtual context | Bounded working prompt, paging/controller, exact episodic/archive store, gists and source re-fetch; MemGPT, MemOS, SCM, ReadAgent | Fixed recent tokens, lexical and embedding retrieval, deterministic paging; count read/write/recompression and missed deadlines |
| Semantic tree or layered retrieval | Bottom-up clusters and summaries, top-down traversal, collapsed tree, incremental tree or domain/category/trace/episode hierarchies; RAPTOR, H-MEM, MemTree, TreeRAG, adRAP | Flat lexical/dense/hybrid retrieval under equal recall/context budget; report tree build/rebuild, fan-out, missed evidence due to bad ancestor |
| Graph/associative memory | Typed entity relations, hyperlinks, community summaries, PPR/associative hops, structured atom notes, graph-based inter-agent experience; HippoRAG, GraphRAG, A-MEM, G-Memory | Exact keyed/relational lookups, flat retrieval, simple adjacency expansion; separate extraction mistakes from graph traversal quality |
| Neural multi-timescale | Working activations, recurrent registers, fast weights, persistent learned weights, gated write/surprise, nested optimizers, continuum update frequencies; Titans, Nested Learning/HOPE/CMS | Frozen model + exact memory, same-sized recurrent cache, write-off and shuffled-write controls, delta versus full consolidation; measure interference, recall after delay and unrelated updates |
| Procedural/experience hierarchy | Episodic trajectory -> reviewed semantic lesson -> reusable policy, option, procedure/skill; hierarchical hindsight reflection/H²R, Hierarchical Experience Memory, LEGOMem, MemRL, Agentic Memory | Reuse raw trajectories, retrieval only, fixed checked procedures, offline learned policy; measure transfer, regression, revision and invalidated skills |

Names in this table are maintainer-supplied search leads until checked against primary sources. Author dates, numerical latency claims and exact implementation descriptions from the supplied overview must be independently verified before ledger ingestion.

## Integrated architecture: multiple kinds of memory, multiple timescales

1. **Authority boundary:** exact append-only authorized observations with capture/effective timestamps, stable IDs, origin revisions, content hashes, permissions and corrections. Preserve original bytes; no summary or model weight substitutes for this.
2. **Active working memory:** goal, current constraints, typed state, unresolved questions, source IDs and immediate action plan; enforce context budget. Controller promotes relevant state into prompt and evicts only references with recoverable backing.
3. **Episodic store:** durable task episodes and event sequences grouped by task, time, actor and revision; source pointers remain addressable, including superseded versions within retention policy.
4. **Semantic memory:** versioned entities, relations, derived facts, tree/graph summaries and alternate hypotheses. Hierarchical route by scope, retrieve leaf evidence, verify meaning and temporal truth. Abstraction is lossy; attach dependency lists and invalidate when a supporting or potentially relevant source changes.
5. **Procedural memory:** versioned workflows, options, reusable skills, examples and failure constraints, with evidence, applicability conditions, acceptance tests, owner and release state. Do not promote every observed solution. Policy changes revoke or revalidate dependent procedures.
6. **Neural continuum:** fast weights/latent recurrent state for within-task adaptation, slower trainable adapters for reviewed generalization, frozen or infrequent backbone updates. Isolate neural inference from exact truth and authorization; label which neural memory survives restart. Measure actual task recall and transfer rather than training loss.
7. **Controller:** exact scope restriction before search; query-type/uncertainty-aware routing among tiers; budget and latency-aware cache/promotion; fall back to raw record then ask or hold when source is missing. Log maintenance and review time as part of cost. Use Q15 probabilistic belief separately from established facts.

This is one candidate composition to be ablated. Prefer exact indexes for exact keys, cheap sparse search for ordinary text, and only pay hierarchy/graph/neural overhead where a matched evaluation shows a real benefit. Sharing a tier between agent teams does not imply each member has the same access rights.

## When to call a tier useful

- **Retention:** byte/canonical integrity and complete authorized histories, after crash and correction. Distinguish deletion policy from evicting context.
- **Recall:** source-linked current and historical evidence at fixed token/read/latency budgets; multi-hop and contradictory evidence, not just needle retrieval. Count wrong answers and abstentions.
- **Consolidation:** maintenance costs, timestamped summaries and dependency graphs, false abstraction and evidence skipped due to routing; compare periodic full refresh vs incremental.
- **Forgetting and interference:** known exact readback before and after distractors/revisions and rollback, unrelated facts, performance after new tasks, catastrophic forgetting; measure learned weight footprint separately from external archive.
- **Procedural transfer:** unseen task families, exact checker, reuse benefit vs retrieval of raw examples, invalidation under shifted rules/goals, time-to-correct-skill, review cost.
- **Privacy/permission:** scope isolation before retrieval, no stale permission release, historical/source provenance, deletion handling and cross-agent access. Use synthetic controlled permissions for evaluation; no real private data needed.
- **Operating economics:** query latency distribution including cold start, indexing/embedding/summary cost, peak RAM, storage, bytes read, recomputation under corrections, accepted useful outcomes per complete task, break-even workload length. Power unknown until X01 reopened.

## Next experimental sequence

1. **Real text hierarchy vs flat retrieval.** Select separate public LongMemEval sessions/questions (reuse X113/X114 only as development) or a new pinned corpus with nested text source structure and evidence annotations. Freeze token/read budget and train vs test split by conversation. Compare recent, lexical, dense, hybrid, deterministic session hierarchy, learned/tree summary route, collapsed tree and graph association. Use **same leaf evidence** and independent source-grounded recall, not self-judged prose. Sweep history length and query type. Keep source retrieval separate from reader accuracy.
2. **Incremental revision and cost.** Inject typed corrections/retractions, late events, missing source, changes to permissions and goals. Compare full rebuild, blind winner-dependency, complete potential dependency and scoped incremental refresh. Hold releases until current and independently attested. Count correct historical/current read, stale leaks, rebuild time, read time, storage and break-even after writes. Reuse X123/X124/X131 substrates and exact SQL oracle.
3. **Multiple neural timescales.** Freeze matched data, total memory and update/forward budget: frozen retrieval, recency cache/register, fast-weight update, fast+slow learned state; write-on/off, shuffled, zeroed, stale, rollback and unrelated-update controls. Assess exact recall at delays and new task transfer, not only next-token loss; retain external exact archive.
4. **Procedural experience promotion.** Derive candidate typed workflow from reviewed successful traces, compare raw retrieval, simple replay, checked reusable procedure and learned routing; hold out dependency/goal changes. Verify correct steps and failures, measure learning amortization and stale-skill invalidation. Use X135 dependency advisory or X60 checked runtime as benign work examples.
5. **Controller decision policy.** Integrate hierarchy with Q15 calibrated uncertainty. In cases where high-level summary can't prove answer, decide read more, recover exact state, ask, escalate or hold. Same resource allocation across flat and hierarchical controllers, compare at matched verified yield. No claim that source occurrence proves semantic correctness.

See [evidence-led stack](evidence-led-memory-stack.md), [neuralese recurrence](neuralese-recurrence-memory.md), [fast-weight evidence](fast-weight-memory-evidence.md), [probabilistic modeling](probabilistic-generative-energy-models.md). Existing evidence strongly supports exact durable state, but not universal benefits of neural adaptation or dense retrieval. X115 recent-context loss was competitive with full history on its narrow task; X117 exact archival rollback was superior to coupled updates. Use these as controls rather than assume tiers always help.
