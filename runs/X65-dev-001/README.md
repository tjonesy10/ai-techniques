# X65 crash-consistent derived memory

Registered e026e573c217eee67aea5aefacd5ab8f02487fbe; implementation and independent auditor frozen at bc7576e042f42d9456465b832c6b1210afd0558a. Two new generated mixes, each 24 batches with 24 view requests, three policies. Actual child processes deliberately exit with code 71 at frozen points; no external effects.

| Mix | Policy | Stale / 576 | Cache hits | Source rows scanned | Elapsed s |
|---|---|---:|---:|---:|---:|
| Sparse | Atomic global | 0 | 0 | 147576 | 0.497 |
| Sparse | Split source/cache | 23 | 407 | 43314 | 0.387 |
| Sparse | Atomic scoped | 0 | 394 | 46642 | 0.385 |
| Broad | Atomic global | 0 | 0 | 147576 | 0.464 |
| Broad | Split source/cache | 16 | 131 | 114006 | 0.554 |
| Broad | Atomic scoped | 0 | 110 | 119392 | 0.629 |

The split negative control commits source and idempotency receipt before invalidating derived answers. Crash after first commit leaves stale facts, and retry wrongly considers invalidation already done. Atomic scoped invalidation prevents this under tested local boundaries and reduces scans 68.4% sparse / 19.1% broad versus atomic global. Broad elapsed is slower despite reduced scans; SQLite overhead and process startup included. Final files 98,304 bytes per sparse case, 106,496 per broad. Both atomic candidates converge with no stale results, no duplicate event/query receipts; all six cases together: 48 actual exits, 144 event receipts, 3,456 fresh-labeled query reads, 138 explicitly historical replays, 576 rejected collision/stale probes. A fresh label binds the request to the current revision, not correctness; split shows a label alone is insufficient. Auditor uses current actual data to judge freshness, independent of cache. Eight corrupt receipts rejected, four tests pass.

## Reproduce

From repo root, set absolute PYTHONPATH to runtime and benchmarks/derived_memory; run benchmarks/durable_derived/evaluate.py in scratch directory, then verify.py (requires the six SQLite files from evaluation). Python 3.12.16, standard library SQLite; no weights or private data. Run unittest discover -s benchmarks/durable_derived -p 'test_*.py' with same PYTHONPATH. Reconstruct report.json by concatenating report.part*.gz.b64 lexically, base64 decoding, gzip decompressing. SHA256 5db8e962e0e59353bccbaecc7f7513f0d36e10243087b8f8ca470fb93ede1cec. Exact restoration verified; independently recompute source and compare actual durable database contents when rerunning. No database files committed, generated from code.

Scope: trusted complete change feed, fixed typed views, local SQLite, serial scheduling with deliberate abrupt process exits, not electrical power loss, distributed transactions or adversarial writes. Next test concurrent source event and query producers and compare serialized commit coordination; avoid using historical receipts as new authorization.
