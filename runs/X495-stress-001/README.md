# X495: progressive certified heads, synthetic numerical stress

**Four of six gates; no recommendation for a new real-feature replay.** The two trained heads are authentic X494 coefficients, but the 320 vectors are generated, not actual Dory features or task examples. This tests mathematical signs only. No semantic labels, model speedup, or acceptance authority follows.

Frozen protocol: [X495](../../docs/wsp-progressive-head-protocol.md), published commit recorded in `freeze`. Reproduce from repo root: `OPENBLAS_NUM_THREADS=1 python3 -m tools.x495_progressive`. Uses Python 3.12, NumPy and exact Fraction arithmetic. Full run CPU 14.878 seconds including rational audit, compilation and repeated execution; no model forwards.

| Head/depth | Global int4 | Global int8 | Block int4 | Block int8 | Progressive |
|---|---:|---:|---:|---:|---:|
| 1 guarded /160 | 1 | 135 | 31 | 144 | 141 |
| 2 guarded /160 | 1 | 128 | 37 | 144 | 136 |
| Serialized bytes (each depth) | 1,627 | 3,163 | 2,053 | 3,589 | 4,021 |
| Depth 1 CPU seconds | .092 | .041 | .113 | .120 | .174 |
| Depth 2 CPU seconds | .077 | .040 | .181 | .123 | .204 |

All 1,600 independently checked rational score/error observations matched executable integer scores. No guarded release had the wrong reference sign, and all 42 altered artifacts (plus rechecksummed altered bodies, wrong revisions and malformed inputs) were rejected. Both fixed and progressive artifacts reproduced exactly; output sequences matched on rerun. The global comparison uses a conservative integer norm check on every generated input, independent of the exact audit. Block norm certificates were independently verified against rational squared coefficient differences. These are bounded tests of the implementation, not a proof of its general correctness.

Per-block fixed int8 recovered 25 additional decisions over the global int8 across the two heads (288 vs 263, +7.81 percentage points), not the frozen +10pp requirement. Gate 3 fails even if interpreted pooled rather than per head. Progressive readout released 277/320, within five percentage points of block int8 for each head, but refined 252/320, so most calls needed both planes. Mean logical payload reads 3,640 and 3,566 bytes, respectively (90.52% and 88.68% of full progressive artifact); first misses the 90% gate. Block int4 is 5.99x smaller than FP32 weights+bias; progressive artifact is 1.12x the block int8. However, full SHA authentication inspects the whole artifact on every call, and the logical read count is **not** physical I/O saved. A trusted immutable artifact/cache might avoid reauthentication, but was not measured here. The progressive CPU cost is already higher than block8 or global8. No economic case.

Gate outcomes: true, true, false, true, false, true. Full category breakdown and timings in `summary.json`; all per-row scores, bounds, decision and logical bytes in `receipts.jsonl.gz`.

## Handoff

Do not keep tuning numerical head bounds on this synthetic stress set. The bottleneck is acquiring and reusing semantically verified skills at low total cost. In W1/W2, test a durable typed skill dispatcher on new independent text tasks: cheap exact specialist, uncertain model proposal only on otherwise unsupported tasks, independently adjudicated result, version-bound cache, and correction/revision invalidation. Measure full cost including feature extraction if a model is used, cold allocation, audit, misses and model calls. If there is no actual model backend in an iteration, report only the deterministic/typed portion; never call a replayed numerical score a fresh model inference.
