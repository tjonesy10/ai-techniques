# X239: frozen compact NLI fails to assign roles to existing numeric evidence

**3/5 gates; do not adopt.** Actual local quantized MiniLM2 NLI (82.82 MB ONNX, same pinned Apache-2.0 checkpoint as X197, CPU two threads). Development reuse of X238 eight annotated traces, not new holdout. All 21 correct tuples' component amounts are in the source-scoped candidate pool. The hard part is binding the amount to the right period, not finding the digits or merely retrieving evidence.

| Policy | Correct tuples / 21 | Extra/wrong | Precision | Recall |
|---|---:|---:|---:|---:|
| X238 format-specific parser | 5 | 1 | 83.3% | 23.8% |
| First two money occurrences in unit span | 16 | 5 | 76.2% | 76.2% |
| Frozen NLI top-ranked independent numeric roles | 5 | 16 | 23.8% | 23.8% |
| NLI both roles >=.90 and >=.10 margin | 1 | 0 | 100% (1 output) | 4.8% |

NLI does not improve recall over the frozen regex parser; gated precision is one isolated accepted result, not a reliable 95% estimator. The cheap first-two baseline substantially outperforms NLI, but still has five wrong tuples and cannot authorize use. Both key acceptance gates fail. Use source-bound numeric candidates and independent role/constraint verification; next test typed label-to-value relation extraction and abstention on new traces, not retraining on these and claiming holdout.

152 inference pairs, 19,600 effective tokens, no token truncation. CPU harness 4.927s incl model hash verification/load, prep and result scoring; local model/session load 0.803s, tokenization 0.073s, inference 3.585s, peak RSS 342388 KiB. Regex-only component 0.87ms and span+job construction 0.81ms; component figures omit shared input acquisition and whole report; no production latency or energy claim. Inference consumed resources even on all rejected/incorrect candidates.

Independent arithmetic audit recomputes entailment probability on all152 stored logit vectors, independently reranks 16 model/event outcomes, checks all32 policy-event counts, six controls; separate process repeats logits and predictions byte-exact and all aggregates equal except measured timing/RSS. No private material, raw source text, official grade, model weight changes or real effects published/executed. Manual source annotations are not independent human rubrics.

[Protocol](../../docs/cooperation-nli-typed-proposal-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [logits](logits.json) · [predictions](predictions.json). Freeze 59a1441200d4f5de994c5f95f8bf3063f01e9cab.

```sh
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 /tmp/labvenv/bin/python -m tools.x239_run
python -m tools.x239_audit
```
