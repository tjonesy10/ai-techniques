# X173: independent transfer of a 12-feature evidence ranker

**Direct external transfer passes the registered gate.** The FinQA-trained ranker improves complete mapped evidence on 1,663 independently authored TAT-QA gold questions from 1,373 to 1,442 (+4.15 pp) at the exact same item count, while reducing selected bytes by 36.1%. No training or tuning on TAT-QA. The prose-only regression from FinQA persists; transfer is not uniform.

[Protocol](../../docs/tatqa-external-evidence-transfer-protocol.md) · [preregistration](preregistration.json) · [pinned dataset](source-manifest.json). Registration `f607a690425c7fdb322367e86b3ccdcc22164282`, implementation freeze `fa39036eccf03ac5c93dafc94cfd668e45ba0f1e`. Author-released [TAT-QA gold test](https://github.com/NExTplusplus/TAT-QA/tree/870accc41953dcde885aabeb963d94aabdc0fbc3/dataset_raw), dataset CC BY 4.0 per pinned README; local aggregate only. All 1,663 questions/277 contexts; three empty mapping sets counted incomplete, zero out-of-bounds mapping records. 1,969 mapped source item references. Supplied originating context is privileged; each paragraph or table row competes without using source type annotation, mapped coordinates, answer, scale, facts or derivation. Exact X172 feature extraction/operator and FinQA-only training repeated from scratch (191,354 candidates/10,691 positives, 1,439 serialized bytes). No target label used in fit or ranking.

| Policy | Complete mapped evidence | Micro recall | Selected items | Selected UTF-8 bytes |
|---|---:|---:|---:|---:|
| BM25 @1 | 754 | 42.46% | 1,663 | 301,481 |
| BM25 @3 | 1,172 | 67.19% | 4,989 | 896,025 |
| BM25 @5 | 1,373 | 78.72% | 8,315 | 1,483,015 |
| BM25 @8 | 1,509 | 88.83% | 13,160 | 2,142,336 |
| Learned @1 | 775 | 45.71% | 1,663 | 216,031 |
| Learned @3 | 1,291 | 75.32% | 4,989 | 617,895 |
| Learned @5 | 1,442 | 85.68% | 8,315 | 947,203 |
| Learned @8 | 1,564 | 93.80% | 13,160 | 1,505,767 |
| Fusion @1 | 765 | 44.29% | 1,663 | 270,162 |
| Fusion @3 | 1,278 | 74.05% | 4,989 | 712,417 |
| Fusion @5 | 1,428 | 83.39% | 8,315 | 1,173,509 |
| Fusion @8 | 1,541 | 91.72% | 13,160 | 1,803,136 |
| Balanced fusion @5 | 1,378 | 80.29% | 8,315 | 1,370,254 |

| Annotated source type (evaluation only) | BM25 @5 | Direct learned @5 | Fusion @5 | Balanced @5 |
|---|---:|---:|---:|---:|
| Text, 381 | 375 (98.43%) | 343 (90.03%) | 360 (94.49%) | 367 (96.33%) |
| Table, 736 | 576 (78.26%) | 643 (87.36%) | 622 (84.51%) | 578 (78.53%) |
| Table-text, 546 | 422 (77.29%) | 456 (83.52%) | 446 (81.68%) | 433 (79.30%) |

Mapped evidence is not necessarily complete supporting evidence. Of 546 table-text questions, actual released location mapping has table only for 473, text only for 64, both for nine; table-only stratum includes three empty mappings. Thus the mixed-source improvement is on *mapped locations*, not full mixed-modality evidence. A source-aware learned/lexical router and role-aware binding still needed. Fusion partly recovers prose regression at a cost to total completeness and bytes; fixed balancing loses most learned gain. All gold type information is audit-only.

FinQA fit 3.186 s, repeat 3.241 s; target BM25 shared candidate serialization/score/rank 0.347/0.367 s, extra learned feature+score 0.525/0.521 s, total 0.872/0.887 s. Fusion and balance extra 0.025/0.024 s. Peak process RSS 445,816/445,776 KiB includes source and training data. Bytes are serialized candidate text, not LLM tokens. Independent source-ID and map-bound reconstruction, independent BM25 score parity, all rank outputs and 21,619 policy outcomes (1,663 × 13), six corruptions and exact repeat. No model answer generation or energy measurement.

```sh
python -m tools.x173_run /path/to/finqa /path/to/tatqa
python -m tools.x173_run /path/to/finqa /path/to/tatqa --repeat
python -m tools.x173_audit /path/to/tatqa
```

[Audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
