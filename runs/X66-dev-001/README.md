# X66-dev-001

Frozen implementation: `2723c7ee4d818b31ddd81396534787c47952475e`. Two fresh generated mixes, 96 cases paired across three policies; 24 additional actual source mutation/publication races. Results are local development evidence, not a secret benchmark.

| Policy | Correct releases | Stale releases | Unnecessary denials | Correct denials | Additional source rows examined |
|---|---:|---:|---:|---:|---:|
| Prior fresh flag | 66 | 30 | 0 | 0 | 0 |
| Strict revision | 16 | 0 | 50 | 30 | 0 |
| Semantic revalidation | 66 | 0 | 0 | 30 | 5120 |

All 24 race receipts matched the source at their transaction's revision (22 before mutation, 2 after); replay returned the exact stored historical receipt. Independent SQL recomputation and actual SQLite table/integrity audits passed for 312 observations; six corrupted controls rejected. Two new unit tests passed. Whole evaluation 0.636 s, audit 0.220 s. Per-policy elapsed sums 0.097/0.095/0.098 s, single pass, not a speed claim. No power measured.

Reproduce from repository root:

```sh
export PYTHONPATH=runtime:benchmarks/derived_publication
python3 benchmarks/derived_publication/evaluate.py /tmp/x66-fresh > /tmp/x66-raw.json
python3 benchmarks/derived_publication/verify.py /tmp/x66-raw.json /tmp/x66-fresh
python3 -m unittest discover -s benchmarks/derived_publication -p 'test*.py'
```

Stored raw gzip+base64 archive decompresses byte-exactly to 167243 bytes, SHA256 `599f79da932ecb3d0cacd1fda67c4ae98bfd5e47a5c0a5234cdf8b6b35fbd83c`. Race ordering and elapsed vary. Reverification without DB accepts archived stored rows; rerun with DB for actual integrity check. Scope: local write transaction, typed views, trusted source feed; never call an old publication current merely because it was valid when committed. Next: integrate a downstream scoped action that consumes a publication under current authority, or move to a different external task domain to test the composed runtime.
