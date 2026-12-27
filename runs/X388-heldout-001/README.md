# X388: Count-based typed program topology with graph-constrained decoding

[Protocol](../../docs/kqa-pro-topology.md) · [Pinned source](../../benchmarks/kqa-pro/x388-source.json) · [Audit](audit.json)

Independent source after CFQ X387: KQA Pro annotated KoPL programs and natural-language questions, 12,000 sampled training and 1,000 sampled validation rows. No exact question overlap with selected train; only 19 test topology sequences absent from selected train. Operation type, argument count and ordered relative dependency offsets form each atom; argument values and semantic type compatibility are not checked. Exact sequence is agreement with annotation, not executable program correctness.

| Metric | Nearest full sequence | Factor + greedy | Factor + structural beam |
|---|---:|---:|---:|
| Exact typed topology | 409 | 442 | 577 |
| Proposals | 1,000 | 1,000 | 863 |
| Structurally valid | 1,000 | 717 | 863 |
| Valid but wrong topology | 591 | 275 | 286 |
| Unseen gold topology exact /19 | 0 | 0 | 2 |
| CPU seconds incl. shared work | 4.564 | 6.789 | 6.987 |
| CPU seconds/exact topology | .01116 | .01536 | .01211 |
| Actual serialized prediction bytes | 100,152 | 102,007 | 87,110 |

Factor count bag exact 589/1,000 vs nearest 416; matched atoms 4,192/4,839 vs 3,379/4,839; precision 4,192/4,483 vs 3,379/4,353. The bounded beam increased exact topology from greedy 44.2% to 57.7% and removed all graph-invalid proposals by abstaining when unsatisfiable. It is still wrong on 286 of its 863 structurally valid predictions. Typed graph validity cannot authorize a query. All three receipt corpora independently audited; all three corruptions rejected.

**4/6 gates.** Count +17.3pp, topology +16.8pp, greedy validity/exact improvement, integrity pass. Novel topology gate fails (2 vs >=5); cost-per-exact fails (~8.5% higher than nearest including shared intake). This separate source supports the factorization mechanism in familiar program families but does not demonstrate strong generalization to novel topologies. Only nineteen novel test sequences; a deliberate compositional split would be more informative. 4.314s common data loading, training signatures and vectorization; factor fitting/bigram cost including common 6.761s. Coefficients/intercept 6,813,920 bytes vs nearest normalized sparse matrix 3,770,060 bytes; neither is full deployed storage. Both-arm process peak RSS 622,772 KiB. Audit CPU 1.668s; download, energy and paid compute excluded. No adoption.

Next: separate semantic operator grounding and argument binding from outline synthesis; compare a nearest slot anchor and constrained typed graph retrieval under fresh entities and relation combinations, or sample an explicitly untouched compositional benchmark for novel topology. Evaluate end-to-end execution only in a benign local knowledge base with independently checked gold answers, not from annotated shape alone.
