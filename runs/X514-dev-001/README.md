# X514: revision-bound static import indexing

**Result: all six frozen gates passed.** On three actual repository revisions, a durable content-index cache avoids reparsing unchanged source while rebuilding the graph and reissuing revision-bound receipts. This is a local development result, not a general runtime dependency or test-selection guarantee. [Frozen protocol](../../docs/revision-bound-import-index-protocol.md), [implementation](../../tools/x514_import_index.py), [raw result](result.json).

## Results

| Arm | AST parses across 3 stages | CPU pass 1 (s) | CPU pass 2 (s) | DB bytes |
|---|---:|---:|---:|---:|
| Stage-local direct | 3,284 | 7.3150 | 8.7341 | 1,597,440 |
| Volatile cache | 1,097 | 2.3517 | 3.0963 | 1,597,440 |
| Durable SQLite | 1,097 | 2.5804 | 3.6631 | 2,097,152 |

Durable saves 66.60% of parse calls overall (99.77% warm) and **64.72%, 58.06% full CPU** against re-indexing, including Git archive subprocess CPU, source hashing, graph resolution, closures and durable receipts. It costs 9.73%, 18.31% more CPU than volatile memoization and adds 499,712 DB bytes. Cold durable 2.298/3.317 CPU seconds; two warm stages 0.150/0.131 and 0.143/0.202 seconds, respectively. Archive source bytes 5,531,369, 5,544,437, 5,557,547. Every file is still hashed in every vintage. No network or power measurement. The reference audit took 7.638 CPU seconds separately; audit checks in each arm took 0.058–0.087 CPU seconds, recorded separately; wall includes audit. Peak process RSS 44,080 KiB across all arms, not per arm. Dependency installation occurred concurrently, so wall comparisons are only descriptive; process plus waited-child CPU is the registered metric.

All 19,704 actual stored receipts (3,284 per arm/pass) matched independent reference. Each stream rejected 3,279 stale receipts from earlier revisions, retained 3,279 historical receipts, validated the same historical count during two simulated ingestion gaps and rejected all 16,420 mutated receipt variants. All six output digests identical. The two transitions had 3 and 2 newly added source modules respectively, no removals, and only one changed closure among shared targets at each transition. The small real delta makes this a credible high-reuse use case but not evidence under heavy churn.

## What is actually verified

Candidate uses AST traversal and reverse breadth-first closure; reference uses a separate recursive AST visitor, independent edge filter and forward-path enumeration. They share CPython's parser and fixed import contract, not independent Python runtime semantics. Receipt equality is an offline audit against this reference, not cryptographic attestation or a live authorization boundary. Static absolute local imports only, ignoring relative imports, dynamic imports, package side effects, symbol references and non-Python files; this cannot certify that unlisted tests may be skipped. The current pointer and stored graph evidence are transactionally written, durable DB is reopened at every stage, but there are no actual abrupt process exits or concurrent writers in this run. All sources are our own actual lab revisions, selected before measurement.

## Decision

Adopt content-keyed declaration caching for this narrow class of local indexing operations, not cache-driven release authority. Keep a volatile cache when one agent process is sufficient; SQLite buys durability across connections at the measured overhead. The key architectural lesson is to cache expensive *source interpretation*, not a claim that old interpretation is still the current world state. Re-resolve declarations against the whole current manifest; a new module may activate previously unresolved imports.

Next: freeze a wider actual revision cohort with edits, deletions and renames, assess whether cache benefit survives churn, and test process-exit recovery of current pointer/receipts. Add relative imports only as a separately specified contract with negative tests. Consider using the index to give agents precise change-impact evidence, not to omit required regression checks.

Reproduce with Git history containing the three pinned commits:

```sh
python -m tools.x514_import_index . /tmp/x514-result.json
python -m unittest tests/test_x514_import_index.py -q
```

Verification at publication: 4,450 ledger records valid, preregistrations match, 61 pinned dataset resources valid, internal links resolve, generated findings/frontier/site rebuilt, `git diff --check` clean. Pinned-dependency full regression ran 553 tests, 552 passed and one skipped; three targeted tests passed.
