# X64: derived memory under source mutations

Registered 461e1aae41fcca9d238d6b7aef8a3b8c8d11c347, frozen code and checker 17f9dc72eeb204224841c3a811afb8e49542078a. Two generated workload mixes (6401, one mutation/batch; 6402, eight). Each policy answers 3,840 requests on each mix, all from the same current source sequence. No external data or actual energy measurement.

| Policy | Sparse stale | Sparse scans | Sparse checks | Broad stale | Broad scans | Broad checks |
|---|---:|---:|---:|---:|---:|---:|
| Always | 0 | 983808 | 0 | 0 | 983808 | 0 |
| Global epoch | 0 | 983808 | 0 | 0 | 983808 | 0 |
| Row IDs | 637 | 255626 | 6271 | 363 | 711464 | 25829 |
| Predicate scan | 0 | 264661 | 6204 | 0 | 786030 | 22518 |
| Predicate index | 0 | 264661 | 1362 | 0 | 786030 | 3849 |

The row-only method returns 1,000 stale derived answers, including count, bag, sum and extrema. Predicate indexing cuts complete source-row examinations by 73.1% sparse and 20.1% broad versus global invalidation; dependency checks drop 78.0% / 82.9% versus predicate scan. Scan and indexed policies produce identical fresh answers and cache recomputation counts. Sparse elapsed 0.0387s scan vs 0.0371s indexed; broad 0.0697s vs 0.0711s. Single timings include evaluation and receipt generation, not independent audit; no speedup guarantee. Cache storage serialized bytes exclude source rows, code and fixed index. Row-only stores large ID sets. Full-table scans intentionally identical algorithms under all policies; a real database can use its own indexing and incremental materialized views.

## Reproduce
From repo root, set PYTHONPATH=runtime and run `python3 benchmarks/derived_memory/evaluate.py` in a scratch working directory (use absolute paths for runtime and script). Then `python3 benchmarks/derived_memory/verify.py`; `python3 -m unittest discover -s benchmarks/derived_memory -p 'test_*.py'`. Python 3.12.16, standard library. Independent verifier rebuilds each mutation in SQLite, checks all outputs plus accounting and compute revisions, eight corrupted receipts rejected, four module tests passed. Report only generated data hashes and output receipts. Archive parts use compact lossless dictionary encoding: copy report.part*.gz.b64 into scratch, run archive.py unpack with runtime on PYTHONPATH, check SHA256 7a8a7d4129a133633eb4b86463c87a0cd993387905eaa9eeb9a0924bfc99641d, then verify.py. Original archive restoration was byte exact and re-audited.

Scope: a trusted complete serial feed; source mutation and derived cache update in one process, not crash consistent or concurrency safe. A dependency contract must include negative/predicate reads to protect new matches; a hash of previously read rows alone is insufficient. Next integrate atomic source event log, revision-bound checkpoint and replay or a verified incremental materialized view.
