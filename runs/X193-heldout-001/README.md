# X193: explicit axis separation on fresh airline tables

[Protocol](../../docs/airline-table-hierarchy-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). AIT-QA full 515 human-authored questions, pinned 113 released tables. Original paper gives 116 tables. No fitting, target tuning or pretrained-model calls. 18 tables had no row header (valid); three nonempty dimension mismatches imply 12 question holds. 440 unique answer-matched source coordinates, 57 ambiguous repeated cells, six absent, no multi/empty answers. Exact inferred coordinate not directly annotated; answer matching does not certify provenance for repeats. No answers or metadata entered the rankers.

**Primary fails both registered gates (2/4 overall).** Adaptive context-on-missing-row yields 232/440 (52.73%) unique-coordinate top1 vs leaf216/440 (49.09%), +3.64pp below +5pp; selected bytes 43,837 vs20,658 (2.12x, exceeds 1.5x). Secondary complete @3 passes: 372/515 vs339/515 (+6.41pp). Do not substitute better arm post hoc.

A useful alternative is **separate row/column matching**: axis 243/440 unique top1 (55.23%), 274/515 answer strings (53.20%), with no trained model. Leaf 216/440 and 246/515; separate axes improve +6.14pp and +5.44pp, respectively, for 1.58x selected bytes. It beats full hierarchy concatenation on both top1 counts. Ranking time 0.276s total across all questions (shared candidate construction 0.045s, data read/parse 0.008s extra); not response/LLM serving latency. Paper's RCI reported 51.84% after choosing a transform across three variants; our metric, released table count and preprocessing may differ, so no direct superiority claim.

| Arm | Complete @1 /515 | Unique @1 /440 | Complete @3 /515 | Complete @5 /515 | Top1 evidence bytes |
|---|---:|---:|---:|---:|---:|
| leaf | 246 | 216 | 339 | 381 | 20,658 |
| full | 268 | 237 | 357 | 395 | 31,991 |
| axis | 274 | 243 | 375 | 404 | 32,650 |
| row_context | 130 | 107 | 316 | 392 | 95,223 |
| adaptive | 263 | 232 | 372 | 416 | 43,837 |

On 146 questions marked hierarchy-required, full 74/146 answer strings vs leaf59; inferred coordinate 65/126 vs51 (axis68/126). Context-on-missing-row regresses 7→2/84 answer matches on missing-row questions, while separate axes get 17/84. Blanket additional neighbor context is much worse at top1 and larger in bytes:130/515, 95,223 bytes. Top5 can partially compensate, but increases selection costs. Paraphrases remain difficult: among 72 named groups, all correct 24 leaf/25 full/26 axis/11 row-context/24 adaptive. This is a fresh domain, no independent sample beyond these data, and all metrics are lexical retrieval, not independently released numerical reasoning.

**Audit:** 28,136 numeric or text body candidates over 515 queries; 7,725 arm/k policy outcomes independently reconstructed (all selected ranks and score/coordinate/bytes/answer matches), six corruptions rejected, byte-identical repeat. [Audit](audit.json). First complete run 1.280s, peak RSS153,744 KiB (imports including NumPy through tokenizer module); repeat 1.240s, 153,648 KiB. Independent audit1.164s,21,384 KiB. [Timing](timing.json) · [Repeat](repeat-timing.json). Raw answers and receipts remain local. No energy or human review measured.

```sh
python -m tools.x193_run /path/to/AITQA /tmp/x193-first
python -m tools.x193_run /path/to/AITQA /tmp/x193-repeat
python -m tools.x193_audit /path/to/AITQA /tmp/x193-first /tmp/x193-repeat /tmp/x193-audit.json
```

Next: test trained header-aware source ranking on fresh held-out table groups and compact role-separated retrieval with explicitly selected evidence instead of indiscriminate row context. Use source-disjoint training or grouped evaluation.
