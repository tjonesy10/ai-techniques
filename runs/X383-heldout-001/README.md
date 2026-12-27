# X383: BEAM 500K whole-turn retrieval

**5/6 preregistered gates; do not adopt diversity policy.** [Protocol](../../docs/beam-diversified-retrieval-protocol.md), [source](../../benchmarks/beam/x383-source.json), [freeze](preregistration.json), [audit](audit.json). The 35 public conversations contain 77.59 MB of original text and 700 probing questions; 629 have valid nonempty annotated source coordinates, 71 have no source field, none unresolved. Across exact chat/turn content, seed object/title, profile and narrative hashes, no overlap with the 100K development split; numeric IDs repeat. Exact-content disjointness is not independent generation or semantic disjointness.

| Arm | Complete / 629 | Annotated IDs / 2,680 | Bytes across 700 queries | CPU seconds |
|---|---:|---:|---:|---:|
| Flat BM25, 8 turns | 173 | 510 | 9,943,941 | 4.653 |
| Flat BM25, 32 turns | 205 | 578 | 11,434,802 | 4.803 |
| Density BM25, 32 turns | 298 | 863 | 5,816,299 | 4.543 |
| Diversity, 32 turns | 282 | 826 | 5,835,380 | 7.089 |

At at most 16KiB per query, the preregistered diversity arm gains 12.24 percentage points complete retrieval over the matched-cap baseline (44.8% vs 32.6%), higher micro-recall, 49.0% fewer returned bytes and 1.48x CPU. But it fails its event-ordering gate: **0/70 complete in all four arms**, though it hits more annotated coordinates (122/904 vs 21/904 for flat32). None of these 70 cases exceed 32-turn/16KiB reference budget. Summarization is 1/70 in flat arms and zero for both candidates; 43/70 valid summarization reference sets exceed the 32-turn/16KiB budget. 48/629 overall reference sets are infeasible for 32-turn arms, 109/629 for flat8.

The simpler density arm is descriptively strongest: +14.79 points complete vs flat32, 49.1% fewer bytes, 5.4% less CPU, temporal retrieval 61/70 vs 39/70 and knowledge-update 53/69 vs 38/69. It was not the preregistered adoption candidate, so this is not an adoption certificate. Density is a useful candidate to freeze on a fresh corpus. Both short-turn methods return more turns, and could incur additional per-turn formatting overhead; bytes count original content only. No actual model answered the questions. The independent coordinate auditor checks all 2,800 receipts, source/byte/reference membership and budget, and rejects an altered byte claim. Source annotations are not a semantic sufficiency guarantee. Total scorer wall 21.47s and process max RSS 183.8MiB; audit 0.80 CPU-s, 175.5MiB. No power measurements or model inference.

Next: evaluate density against the same cap on a distinct 1M split after the same source disjointness preflight. Event-ordering requires a different hypothesis: explicit per-event query decomposition and chronological fact associations rather than generic diversity. Need independently verified evidence spans before counting span retrieval as adequate. Preserve these failures; no post-hoc threshold corrections.
