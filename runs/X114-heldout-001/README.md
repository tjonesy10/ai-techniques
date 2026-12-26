# X114: real compact readers of updated and temporal memory

**Registered gates:** 135M: oracle False, retrieved-relative True, conditional grounding None; 360M: oracle False, retrieved-relative True, conditional grounding None.

Pinned [protocol](../../docs/longmemeval-compact-reader-experiment.md) and [registration](preregistration.json). Eighteen new SHA-selected, favorable extractive questions (10 updates, 8 temporal) from the official LongMemEval cleaned small source; disjoint from X113. Source eligibility counts {'knowledge-update': 50, 'temporal-reasoning': 31}. No gold answer enters any model prompt; oracle uses evidence IDs only. Source dialogue and generated strings stay local. Exact match is conservative and not official LongMemEval semantic QA.

| Model | Evidence | Exact /18 | Unknown/empty | Gold span present | Gold session present | Grounded exact | Wrong grounded | Wrong nonabstained |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 135M | none | 1 | 0 | 0 | 0 | 0 | 0 | 17 |
| 135M | oracle | 0 | 0 | 17 | 18 | 0 | 0 | 18 |
| 135M | retrieved | 0 | 0 | 15 | 17 | 0 | 0 | 18 |
| 135M | latest | 0 | 0 | 8 | 9 | 0 | 0 | 18 |
| 360M | none | 0 | 4 | 0 | 0 | 0 | 0 | 14 |
| 360M | oracle | 0 | 2 | 17 | 18 | 0 | 3 | 16 |
| 360M | retrieved | 0 | 0 | 15 | 17 | 0 | 5 | 18 |
| 360M | latest | 0 | 1 | 8 | 9 | 0 | 3 | 17 |

By question type (strict exact, not grounding):

| Model | Evidence | Update /10 | Temporal /8 |
|---|---|---:|---:|
| 135M | none | 0 | 1 |
| 135M | oracle | 0 | 0 |
| 135M | retrieved | 0 | 0 |
| 135M | latest | 0 | 0 |
| 360M | none | 0 | 0 |
| 360M | oracle | 0 | 0 |
| 360M | retrieved | 0 | 0 |
| 360M | latest | 0 | 0 |

Neither reader produced a strict exact oracle or retrieved-context answer (0/18 per model and mode), even though oracle packing contained the normalized gold span in 17/18 and retrieved packing contained it in 15/18. Secondary normalized gold substring counts in oracle/retrieved outputs were 1/3 (135M) and 2/0 (360M), respectively; this is not semantic QA. Thus exact-source retrieval alone is insufficient on this workload. The 360M model still emitted five wrong verbatim-grounded retrieved answers. The filter gate cannot be evaluated for correct retention because there are no strict correct retrieved answers.

The source-span filter only tests whether the generated short string exists verbatim in a supplied user chunk; a stale value can meet that condition. It is not evidence of current truth and is not an authorization mechanism. The oracle requirement is prerequisite; a relative retrieval gate alone cannot demonstrate competence. Do not generalize beyond this small extractive subset.

## Cost and reproducibility

Whole run 272.671s shell, 2,848,304 KiB peak RSS; source hash/load 3.696s, shared context preparation 1.247s. Each batch contains all four evidence modes; padding and generation are shared, so **no fabricated per-mode timing**. Model cold load, batch totals and medians:

| Model | Checkpoint file B | Float32 parameter B | Setup s | All 18 batches s | Median batch s |
|---|---:|---:|---:|---:|---:|
| 135M | 269,060,552 | 538,060,032 | 0.220 | 70.025 | 4.244 |
| 360M | 723,674,912 | 1,447,284,480 | 0.491 | 189.378 | 10.540 |

Separate context/scoring auditor: 144 decisions, 14 asset hashes, all 6 corruptions rejected, 19.710s. Repeated first two fixed histories on each model in separate process: {'135M': {'rows': 8, 'exact': True}, '360M': {'rows': 8, 'exact': True}}; 46.569s shell. Not independent model-implementation reproduction. No watts. [Aggregate receipt](summary.json) includes exact input and generated token counts, strata, hash receipts, gate evaluations and timings.

Reproduce using [X106 135M asset manifest](../X106-dev-001/assets.json) and [X108 360M asset manifest](../X108-dev-001/assets.json), source hash in protocol, Python 3.12, torch 2.8.0+cpu, Transformers 4.56.2, ONNX Runtime 1.24.3 (lexical helper import only), four threads, one BLAS thread.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/longmemeval_compact_reader.py SOURCE MODEL135 MODEL360 LOCAL_OUT
python tools/longmemeval_compact_reader_audit.py SOURCE MODEL135 MODEL360 LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/longmemeval_compact_reader.py SOURCE MODEL135 MODEL360 REPEAT_OUT --limit 2
```

Next: evaluate role- and time-aware structured facts plus independent evidence/contradiction checks; use retrieval as a proposal, not assurance that memories are correctly interpreted. A separate bounded fast-weight ablation (X115) is preregistered.
