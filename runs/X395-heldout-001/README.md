# X395: LoCoMo multi-scale conversation evidence

**Decision:** 5/6 preregistered gates; do not adopt the tested fusion as an efficiency win. The quality gain transfers to nine new source histories, but CPU exceeds cap. Frozen commit d547693fc0a9cbb8c8e04e6d8bd52361291c996d. [Protocol](../../docs/locomo-multiscale-evidence.md), [source](../../benchmarks/locomo/x395-source.json). Source by Maharana et al., ACL 2024, LoCoMo author release, CC BY-NC 4.0. Noncommercial research, no source text or multimedia redistributed.

Nine generated long conversations, 1,787 question annotations per arm. 1,777 have distinct resolvable reference sets (2,540 annotated evidence IDs); eight unresolved and two empty excluded from quality denominator, retained for cost/coverage. Cap is actual serialized 4,096 UTF-8 bytes and 16 source turns, including IDs, dates, speakers and escaped text. All packets within both limits. No generated summaries, images, image captions or answer labels in ranking.

| Ranker | All evidence recovered | Micro evidence recall | Serialized bytes across all questions | CPU s |
|---|---:|---:|---:|---:|
| Flat | 933/1777 (52.50%) | 1172/2540 (46.14%) | 5,992,256 | 1.001 |
| Density | 829/1777 (46.65%) | 1031/2540 (40.59%) | 5,101,663 | 1.151 |
| Metadata | 1019/1777 (57.34%) | 1296/2540 (51.02%) | 6,229,827 | 1.212 |
| Fusion | 1160/1777 (65.28%) | 1479/2540 (58.23%) | 6,300,660 | 3.385 |

Fusion improves complete recall by 7.93 points over metadata and 12.77 over flat, and improves all nine histories over metadata. But CPU is 3.38× flat (gate <=2.5×), despite tiny absolute time. Density is 14.86% smaller payload than flat but loses 5.85 points complete coverage: BEAM density gains do not transfer automatically. Metadata alone improves 4.84 points at 1.21× CPU; a reasonable inexpensive candidate to confirm independently. Complete-evidence CPU (index+query/packing, excluding common parse) flat 1.073ms, density 1.388ms, metadata 1.189ms, fusion 2.918ms. No model inference or answer accuracy claim.

| Publisher category | Valid | Flat complete | Density | Metadata | Fusion |
|---|---:|---:|---:|---:|---:|
| 1 | 247 | 19 | 11 | 25 | 30 |
| 2 | 283 | 165 | 141 | 177 | 191 |
| 3 | 78 | 16 | 13 | 17 | 20 |
| 4 | 770 | 476 | 427 | 528 | 604 |
| 5 | 399 | 257 | 237 | 272 | 315 |

Multi-hop category 1 remains weak (30/247 complete). Category 5 is adversarial under the author's QA evaluator; retrieving its annotated IDs is **not** correctly answering an adversarial question or proving answerability. Preserve numerical category labels in audit. The author has separate QA scoring for these categories; this experiment is only reference retrieval.

Independent audit reconstructed all 7,148 chronological packets from exact source, checked bytes, digest, source-coordinate membership, and recounted reference intersection. Three corrupted ID/byte/digest receipts rejected. Shared source decode and extraction CPU 0.033s; combined 6.783 process seconds, 6.784 wall seconds, 64,860 KiB peak RSS, audit separate. No individual arm RAM or wall energy measured. All nine heldout histories are now development; cannot tune fusion and claim independent confirmation on these rows.

Next: replace two-index fusion with one-index neighbor score propagation, or sparse shortlist contextual reranking; test on a disjoint dataset or unused LongMemEval histories and use a hard serialized budget. Retain cheap metadata baseline and compare all costs and multi-hop coverage, not just aggregate.
