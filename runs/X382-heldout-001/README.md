# X382: BEAM 100K published source-coordinate retrieval

**3/5 preregistered gates. Do not adopt rank fusion.** [Protocol](../../docs/beam-source-retrieval-protocol.md), [pinned source manifest](../../benchmarks/beam/x382-source.json), [freeze](preregistration.json), [audit](audit.json). The first physical chat row was inspected for schema only before freeze, excluded entirely. Nineteen remaining chats (11.71MB UTF-8 content) supply 380 probing questions. Of those 337 have nonempty resolved published source IDs; 38 have no source ID field (abstention), five empty; none unresolved. Among valid questions, 35 cannot fit all reference turns under eight turns/16KiB even with perfect ranking.

| Arm | All annotated turns / 337 | Source ID hits / 1,041 | Returned text MB, all 380 | CPU seconds |
|---|---:|---:|---:|---:|
| Recent eight | 0 | 2 | 5.33 | 0.005 |
| Full-turn BM25 | 108 | 309 | 5.67 | 0.652 |
| Window BM25 | 113 | 316 | 4.57 | 1.847 |
| Reciprocal rank fusion | 113 | 321 | 5.24 | 2.147 |

Fusion improves complete coverage by only 1.48 percentage points, not the registered +5; CPU is 3.29× flat, not <=3×. The source micro-recall and both independent audit/corruption gates passed. Window-only ties fusion on complete sets, uses 12.9% fewer retrieved bytes and 14.0% less CPU than fusion, but misses five further annotated IDs. Flat index remains cheapest by CPU per complete evidence set. All 38 event-order questions and 34 valid summarization probes had zero complete retrieval under all four arms; 5/38 ordering and 24/34 summarization exceed whole-turn budget, but even feasible ones failed. Temporal reasoning and knowledge update were easier (fusion 30/38 and 23/38) yet neither is an answer score. Independent evaluator checked all 1,520 retrieval receipts against raw source, including selection identity, reference membership, actual UTF-8 byte counts, no oversize and deliberately changed byte claim. Published references may be incomplete or wrong; this is not the official BEAM graded answer task.

The source was fetched with its pinned SHA-256, not redistributed. Code, aggregate summaries, source coordinates and IDs only. Scorer 4.74s wall / 149MiB process max RSS; audit 0.47 CPU-s / 131MiB max RSS; source download excluded. No model inference, actual power, or claim about full 1M/10M memory. Next: use a **disjoint 500K split** for source-window span packing and explicit order/temporal relations, compare equal bytes; then test actual Dory/Inkling answer synthesis on verified spans. Reuse 100K only as development. Raw receipt archive: `base64 -d report.json.gz.b64 | gzip -d > /tmp/x382-report.json`.
