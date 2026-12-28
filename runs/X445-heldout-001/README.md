# X445: Real manufacturing release vintage replay

[Protocol](../../docs/persistent-worker-g17-vintage-transfer.md) · [Full receipts and source manifest](metrics.json)

**All six frozen gates passed.** Across 480 typed requests over three replay stages, latest-only answered correctly 320 times; exact vintage without invalidation 440; revision-aware exact SQL 480. Both independent HTML parsers agreed on all 80 held-out source cells and 20 non-scored development cells. The quarter-scale replay uses five G.17 industrial-production series, July–October 2026, two units, and the actual November and December publications separated by the Fed's annual revision.

The real Rust/Python/SQLite settlement boundary made 240 first settlements, 120 waits and 120 clarification requests; it blocked all 80 stale current-use receipt rechecks and 400 signed wrong-field controls. The December release changed 38 printed values; two remained numerically identical but were still held as stale. All 40 explicit historical replays were preserved. All four trace-corruption controls distinguished. Full independent repeat SHA-256 `71767a16f0533cac63c788bf1134ee6084de5f12bca55c6aa96447848b4cd18d`.

The annual change from 2017 to 2022 index base is real; the simulated ingestion gap is not a claim that the Fed had no revised data. The source information is public; no real report was sent. HMAC keys and authorities are public test fixtures. No neural inference, text interpretation, production authorization, hardware energy nor broad accuracy is established. Route-only CPU is not complete pipeline cost.

## Reproduce

Fetch the three public releases using exact URLs and verify SHA-256 in the protocol. Build the pinned Rust 1.101.0 kernel as in X444. With the source bytes in a writable directory S and executable receipt_gate under B:

```sh
python3 -m tools.x445_g17_vintages --source "$S" --gate "$B/receipt_gate" --out "$B/metrics.json"
```

Final dual-parser and double audit: 4.128 seconds wall, 2.612 parent + 1.625 child CPU seconds (30,716 KiB parent, 29,484 KiB child peak RSS), excluding acquisition and Rust compilation. Next: a newly frozen text-only query adapter on a disjoint source or held-out report family; retain exact settlement as boundary.
