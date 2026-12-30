# X541: exact-row reuse of validated source snapshots

[Protocol](../../docs/source-snapshot-reuse.md) | [Machine result](result.json) | [Driver](../../tools/x541_snapshot_cache.py)

All six integrity gates and the separate cost gate passed. On the same retrospective 24-document X540 bank, every arm and direction produced the same 94 literal and 102 calculation receipts, 98 stale holds, 588 receipt mutation holds, 10 unqualified turns and sibling forgery holds, 24 scoped revocations and 74 unaffected sibling reads, plus 48 actual before/after-commit exits recovered.

| Complete replay | Forward CPU (s) | Reverse CPU (s) | Forward wall (s) | Reverse wall (s) |
|---|---:|---:|---:|---:|
| Double (old full reconstruction plus duplicate snapshot) | 2.546 | 3.115 | 2.545 | 3.118 |
| Single full reconstruction (strong baseline) | 2.834 | 2.631 | 2.858 | 2.627 |
| One-entry exact-row memo | 2.005 | 1.969 | 2.022 | 1.967 |

Memo saves 29.25% and 25.15% total parent-plus-child CPU relative to single, above the frozen 15% threshold both ways. Single vs double fluctuates; no separate single adoption claim. All arms have 2,121,728 bytes of aggregate closed database files. Preparation excludes the shared cohort construction; timings include installations, authorization, receipt checks, retries, SQLite opens/commits, real forked child CPU, and cleanup. Not peak RAM or a production throughput measurement. The parent cache records 1,662 hits and 48 misses both ways; child counters are not merged.

A separate fixture rewrites raw document, binding raw hash or quantity with recomputed digest after warming the cache, using direct isolated SQLite writes that bypass triggers. Per arm all 432 invalid read/publish/authorize attempts held in both warm and cold verifiers, 72 restored records read correctly. The original signed contract and trusted importer are unchanged; this is not defense against an arbitrary attacker controlling the database, runtime and keys.

The cache is deliberately bounded to one entry and re-reads complete current raw rows in every transaction. It retains verified decoded values only when their raw rows are exactly identical; no cross-transaction permission, contract, or receipt reuse. The public wrapper does not accept a caller-supplied verifier. The experimental backend stays separate from the default. Both directions group turns by document, a favorable locality pattern. Next test independently interleaved documents, restart/cold-start and bounded capacity/memory under fixed safety checks before adopting. Independent semantic source addresses remain missing; no model or energy claim.

Reproduce with the [pinned ConvFinQA source](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), SHA256 `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:

```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 420 python3 -m tools.x541_snapshot_cache /tmp/convfinqa.zip /tmp/x541-result.json
python3 -m unittest tests.test_x541_snapshot -v
```

Preregistration and implementation published in `a27f3e3f6a523dfbf25832f95e5c3ace633cab45` before scoring.

Publication verification: 617 tests (616 passed, one skipped), 4,616 corpus records and 61 pinned resources; preregistration, derived artifact, Markdown links and whitespace checks passed.
