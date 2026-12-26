# X141: semantic grouping helps chronology, not the flat shortlist

On 36 fresh LongMemEval questions and 1,682 sessions, actual 23MB quantized MiniLM embeddings supported more effective semantic groups than fixed chronological groups, but grouping still discarded evidence that a simple flat shortlist found. At the same 16-full-leaf budget, flat prefix retrieval is the better quality choice.

| Method | Recall@5 | All evidence@5 | All@10 | Full exact leaf scores | Term lookup/work |
|---|---:|---:|---:|---:|---:|
| Exact sparse postings | .8972 | 27 | 33 | 1,682 | 9,923 |
| Flat dense | .8532 | 26 | 31 | 0 | 0 |
| RRF | .8958 | 30 | 34 | 1,682 | 9,923 |
| Flat dense top16 + BM25 | .9005 | 30 | 32 | 576 | 7,312 |
| Chronological centroid top2 | .5769 | 12 | 14 | 558 | 7,086 |
| Semantic centroid top2 | .6667 | 16 | 18 | 553 | 7,019 |
| Semantic + top4 fallback | .8866 | 29 | 32 | 594 | 7,526 |
| Exact chronological bound | .8972 | 27 | 33 | 1,625 | 23,473 |
| Exact semantic bound | .8972 | 27 | 33 | 1,597 | 23,104 |

Semantic centroid improves chronological by 8.98 percentage points (gate passes), remains much worse than flat BM25 (gate fails). Full leaf budget passes. Exact semantic bound preserves all 36 top10, but spends more than flat scan's 21,290 lookups (gate fails). The semantic+fallback returns nearly flat quality with more full leaf scores than flat16 and the same full prefix scoring cost plus grouping. Plain postings avoid embedding compute entirely; if an actual neural prefix index already exists, flat16 is a useful candidate for different workloads. Do not assume the index is free.

Candidate 27.778s including 20.434s session embedding and 5.506s parse; peak 2,493,552 KiB. Dense vectors are stored locally only; 631 session prefixes truncated at 128 tokens. Clustering adds 5,586 actual seed-neighbor dot products; query flat dense 1,682 vs centroid 224. Model setup and per-query costs included, exact separate query and setup timing in summary. Audit 6.897s, all six corruption controls rejected. Repeat 26.998s and byte-identical non-time receipt (including vector-derived hashes), not independent neural inference. No semantic answer correctness, production ROI or wall energy proof.

## Reproduce

Pinned X136 model, X113 dataset and earlier receipts; [protocol](../../docs/semantic-hierarchical-retrieval-protocol.md), [preregistration](preregistration.json), [summary](summary.json).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
args=(/tmp/x113-assets/longmemeval_s_cleaned.json /tmp/x113-results/receipt.json /tmp/x114-out/135M.jsonl /tmp/x118-out/receipt.jsonl /tmp/x140-out/receipt.json /tmp/x136-assets)
python -m tools.x141_run "${args[@]}" /tmp/x141-out
python -m tools.x141_audit "${args[@]}" /tmp/x141-out
python -m tools.x141_run "${args[@]}" /tmp/x141-repeat
cmp /tmp/x141-out/receipt.json /tmp/x141-repeat/receipt.json
```

Next: test hierarchy where memory is updated or where procedures are consolidated, not just routing existing small histories. 
