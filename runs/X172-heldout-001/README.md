# X172: mixed-source candidate retrieval

**Registered primary gate passes.** A compact learned numerical-feature ranker increases complete annotated source evidence from 68.88% to 77.42% at equal five-item slots, with 20.0% fewer selected UTF-8 bytes. Crucially it improves table-only questions while hurting text-only and does not improve mixed-source cases. Evidence recall is not semantic operand binding or answer accuracy.

[Protocol](../../docs/finqa-row-evidence-retrieval-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). Registration `509c3398bbcfb4c43bdc4f0772b8d43c9d18a293`, frozen implementation `cb35c326f2495eefed23d0cf84ed300c4e356bd0`. Original 6,251/883/1,147 report-disjoint questions (2,110/299/380 source groups). Known originating report page is a privileged search boundary; no gold modality, gold evidence text, gold program, answer, explanation or upstream retriever scores as input. All table rows and pre/post paragraphs compete, including mixed evidence. No invalid or empty annotated evidence ID sets in dev/test. The 12-feature logistic model trained on 191,354 actual candidate rows, 10,691 positives; serialized pipeline 1,439 bytes, excluding source text, code and runtime.

| Ranking policy | Complete evidence / 1147 | Micro gold-item recall | Selected items | Selected UTF-8 bytes |
|---|---:|---:|---:|---:|
| BM25 @1 | 357 | 34.31% | 1,147 | 179,729 |
| BM25 @3 | 623 | 61.06% | 3,441 | 538,477 |
| BM25 @5 | 790 | 74.62% | 5,735 | 899,995 |
| BM25 @8 | 907 | 83.18% | 9,173 | 1,438,968 |
| Learned @1 | 423 | 45.09% | 1,147 | 160,712 |
| Learned @3 | 768 | 73.62% | 3,441 | 448,362 |
| Learned @5 | 888 | 82.34% | 5,735 | 720,001 |
| Learned @8 | 979 | 89.33% | 9,173 | 1,144,792 |
| Learned adaptive (same aggregate slots as @5) | 885 | 82.82% | 5,735 | 723,960 |

Primary gain +8.54 pp, same 5,735 actual items; 98 additional complete questions **net** (not a guarantee of each previous success preserved). Adaptive global rank allocation slightly improves micro recall but loses three complete questions; prefer fixed depth until stronger policy tested. Learned @3 recovers nearly as many complete cases as BM25 @5 (768 vs 790) at 60% slots and roughly half bytes; not a matched-quality win.

| Test evidence type (audit only) | BM25 @5 | Learned @5 | Learned adaptive |
|---|---:|---:|---:|
| Table only, 706 | 505 (71.53%) | 632 (89.52%) | 628 (88.95%) |
| Text only, 283 | 236 (83.39%) | 207 (73.14%) | 210 (74.20%) |
| Mixed, 158 | 49 (31.01%) | 49 (31.01%) | 47 (29.75%) |

Dev shows similar asymmetry: complete 621→694 overall; table 397→493, text 168→152, mixed 56→49. That supports a future hybrid branch selected by observed features, not gold labels. Any new policy evaluated on this reused test is follow-up, not untouched test confirmation; independent annotated mixed-source corpus required.

Fit including all training feature construction 3.189 s, repeat 3.617 s. Test BM25 preparation/scoring/sort 0.353 s, repeat 0.419 s; learned extra feature+score/sort 0.471 s, repeat 0.602 s, total 0.825/1.021 s. Adaptive allocation alone 0.026/0.030 s extra. Learned quality gain costs more CPU scoring despite lower selected context bytes; byte count is not model token count. Whole process peak RSS ~436 MiB includes all source data and training matrix. No watts or model answer calls.

Independent audit reconstructs candidate IDs from source, verifies disjoint report groups, independently recomputes all dev/test BM25 scores and all policy metrics/budget allocations, checks learned scores against exact repeat, rejects six receipt mutations. 2,030 question records × nine policies = 18,270 policy outcomes, plus exact repeated score receipts. Independent audit does not reimplement optimizer-based model fitting; repeated training and inference are deterministic. Only derived ranks/scores/IDs published. For safety, a complete evidence set does not justify a semantic claim or calculation.

```sh
python tools/x172_run.py /path/to/finqa
python tools/x172_run.py /path/to/finqa --repeat
python tools/x172_audit.py /path/to/finqa
```

[Audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
