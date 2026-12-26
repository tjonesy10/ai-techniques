# X322: Source-only read-tool candidate ranking

[Frozen protocol](../../docs/bfcl-structured-read-candidates-protocol.md). 18 distinct public later-turn single-read dialogues, none of the 12 X320 dialogue IDs. Identical finite candidate pool sourced from current/prior requests and current mock directory names, no gold next action in proposal/ranking.

| Ranking | Whole-pool exact coverage | Top 1 | Top 4 | Top 8 |
|---|---:|---:|---:|---:|
| Generic lexical | 16/18 | 5/18 | 9/18 | 12/18 |
| Hand-authored request cues + known files | 16/18 | 9/18 | 13/18 | 15/18 |

All four gates passed; 0.015619s cumulative CPU for generating and both rankings of all 18 cases, excluding source loading and oracle state replay. The cue ranker still selects nine incorrect top1 candidates; source-only enumeration misses the exact gold action twice. A high-ranking candidate is a proposal, not authority. No real or simulated action execution during scoring; no model inference, official BFCL score, or energy measurement.

Repeat recomputed source and decisions, with independent hash-membership check of all 108 top-k decisions; altered copied boolean rejected. Ranker and selection shared by both evaluators. Next: given fixed candidates, compare actual Dory/Inkling ranking and selective escalation to cheap ranker under full costs, including abstention when none is reliable.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
