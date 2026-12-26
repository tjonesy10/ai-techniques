# X241: scientific quantity-scope diagnostic (held-out)

**Result: 4/5 gates.** Cheap learned relation linking improves F1 but is not reliable enough for autonomous release. The official MeasEval test has 499 gold quantity anchors and 991 gold group-membership pairs among 4,645 candidate pairs. 883 training anchors, 1,648 positive / 8,134 candidate pairs. All source spans match exactly and no documents were excluded.

| Policy | Correct | Wrong | Missing | Precision | Recall | F1 | Exact anchors |
|---|---:|---:|---:|---:|---:|---:|---:|
| All in-source spans | 991 | 3,654 | 0 | 21.33% | 100% | 35.17% | 35/499 |
| Nearest per type | 824 | 449 | 167 | 64.73% | 83.15% | 72.79% | 189/499 |
| Logistic ≥0.5 | 777 | 163 | 214 | 82.66% | 78.41% | 80.48% | 260/499 |
| Logistic ≥0.9 | 542 | 38 | 449 | 93.45% | 54.69% | 69.00% | 204/499 |

A 322,755-byte serialized vectorizer/model reduced wrong links by 63.7% at the 0.5 threshold relative to nearest, but missed more true links. F1 gain 7.69 points passes the registered +5-point gate; high-confidence precision misses the 95% target. The 0.9 threshold is not a calibrated probability.

44/54 evaluation article identifiers also occur in official train (different paragraph filenames). Report this dependence, not a fully independent source-domain sample. In the 10 article nonoverlap slice (83 anchors, 166 positive pairs), F1 rises from 74.02% nearest to 81.85% logistic 0.5, with 26 wrong instead of 74; 0.9 still has six wrong at 93.48% precision / 51.81% recall. This small slice is corroborating, not a standalone replicating experiment.

## Verification and scope

Independent stdlib implementation rebuilt candidate and label census from published group annotations and source offsets; all 4,645 pairs and four policies agree. Six corrupted receipts rejected; repeated model training/scoring generated a byte-identical receipt. See [aggregate summary](summary.json), [protocol](../../docs/measeval-quantity-scope-protocol.md), and [publication](https://aclanthology.org/2021.semeval-1.38/). Data-only upstream archive pinned; no annotation text, per-paragraph labels, or raw receipt redistributed. The local receipt digest permits replay from the official archive. This diagnostic supplies perfect annotation candidates; it does not solve raw-text extraction, causal truth, real-world commitments, or official end-to-end MeasEval.

CPU post-import feature building, fit and eval scoring times are separately reported, about 1.10 s total, peak process RSS 190,316 KiB; no external inference or energy measurement. Source acquisition and human annotation are excluded. Recommended next: a fresh held-out dataset with role/scope errors, use conservative typed binding or request clarification; never interpret a high pair score as authorization or complete claim verification.
