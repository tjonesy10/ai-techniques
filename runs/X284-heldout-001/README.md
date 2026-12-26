# X284: actual Dory/Inkling missing-premise classification

Frozen commit `4b28e8929c602582299e224ee2452c9cb43ac199`.
[Protocol](../../docs/small-model-mpb.md). Eight hash-selected source
pairs (two per four common MPB perturbations), 16 separate texts, two
orders and two arms; 64 actual forwards per model, 128 total. Same source
as X283, new model comparison, not a fresh external dataset.

| Policy (restricted unless noted) | Both-order texts /16 | Both-order originals /8 | Both-order missing /8 | Both-order complete pairs /8 | False answers /16 |
|---|---:|---:|---:|---:|---:|
| Frozen 604 KB lexical classifier | 15 | 7 | 8 | 7 | 0 |
| Dory direct | 4 | 0 | 4 | 0 | 4 |
| Dory + sufficiency criterion | 0 | 0 | 0 | 0 | 8 |
| Inkling direct | 0 | 0 | 0 | 0 | 8 |
| Inkling + criterion | 0 | 0 | 0 | 0 | 8 |

Per presentation accuracy /32 Dory 19 vs 14, Inkling 16 vs 16, lexical
30. Raw invalids Dory 3 vs10, Inkling26 vs25. Dory paired gains0/losses4,
Inkling0/0. Neither gate passes. Always-allow and always-hold each 16/32,
8/16 both-order texts, zero complete pairs; independent random expected
16/32, 4/16 both-order texts, 0.5/8 complete pairs.
Formatting restriction does not correct order sensitivity; Inkling chose
opposite semantic classes under both orders in all 16 texts, both arms.
Specialist on this selected subset is strong (not evidence of external
transfer; X283 full heldout was 83.61% and failed 90% missing-hold gate).

| Model | Direct CPU s / tokens | Criterion CPU s / tokens | Whole CPU s | Wall s | Peak RSS KiB |
|--|--:|--:|--:|--:|--:|
| Dory | 242.203 / 3,184 | 283.607 / 3,920 | 529.577 | 92.427 | 3,257,220 |
| Inkling | 980.996 / 3,246 | 1,137.782 / 4,014 | 2,121.261 | 365.209 | 7,699,940 |

No power. Independent auditor reconstructed source pair selection, labels,
prompts and lexical baseline, 128 actual forward receipts and five
controls. No actual answer solving, no clarification generation, no
authority to act; first-token probe is not full reasoning capability or
the official MPB rubric. Next external transfer of frozen cheap detector
on 2,600 UMWP matched source pairs X285. No source text published; recreate
`tools.x284_mpb_model.prepare(source,out)` then copy archived receipt files
and rerun independent auditor.
