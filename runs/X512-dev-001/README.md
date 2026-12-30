# X512 — durable dirty groups and atomic aggregate refresh

[Preregistered protocol](../../docs/durable-dirty-group-protocol.md), frozen on main at `34636f6e43bf4e22e5210db2d5082b3e04ec1b24`. All six frozen gates pass. A real file-backed, single-database transaction can commit cached exact results, historical stage receipt and invalidation acknowledgement together. The simpler dirty-group set eliminates retained event history; it does not establish a repeatable CPU advantage over the event journal.

## Results

Twelve fresh synthetic seeds 512001–512012, 32 groups of 128 records, 64 reports, 12 stages, 9,216 receipts per arm. Each clean arm and its repeat, and both disrupted incremental arms, matched the independent source replay exactly: 73,728 audited receipts, eight byte-identical streams; no incorrect releases or holds. All use the same exact group contract and SQLite FULL synchronous mode with rollback journal. These are local process-exit tests, not loss of host power or filesystem failure.

| Clean arm | CPU seconds | Repeat CPU seconds | Source rows read | Invalidation rows read | Max retained invalidation rows per seed | Peak main DB bytes |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 1.665712 | 1.490902 | 589,836 | 0 | 0 | 237,568 |
| Journal | 0.576355 | 0.730967 | 122,869 | 588 | 49 | 253,952 |
| Dirty set | 0.543434 | 0.843693 | 122,869 | 576 | 0 | 249,856 |

Dirty set uses 79.17% fewer source rows and 67.38% less CPU than direct in the first run, 43.41% less in repeat. First dirty set CPU is 0.943x journal, repeat 1.154x journal; the repeat exceeds the 1.10x first-run gate. Do not claim that dirty sets run faster than journals generally. Clean logical invalidation inserts can be recounted from the read counts because each stage acknowledges every outstanding mark, and the initial state has no marks: 588 journal events, 576 unique dirty group insertions and 576 deletions. Actual physical writes, attempted duplicate trigger inserts and SQLite page I/O were not instrumented. Peak main database file size excludes transient rollback sidecar; memory peak is shared across arms, not per-arm: 21,740 KiB clean, 21,456 KiB repeat, 23,692 KiB crash (parent only).

## Recovery

72 actual child process exits (24 at each of after-cache/before-ack, after-ack/before-commit, after-commit/before-return). All 48 precommit cases recovered identical prior cache, frontier, receipt, source and invalidation states. Each of those histories received an additional committed same-row revision before retry. All 24 postcommit receipts were present and replayed idempotently; all 24 rolled-back source edits left state intact. Unsafe split acknowledgement would issue 24 stale revocation releases. Mutation control is a counterfactual using prior exact state, not an actual vulnerable worker. A separate reference reconstructs the source mapping, exact membership, SHA-256 and median via statistics.median_low; no SQLite trigger or cache from the candidate is used for acceptance.

Crash replay includes snapshot inspection, child launch/wait, failed and successful work. Journal parent+child CPU 1.728096s (wall 1.745686s); dirty 1.518402s (wall 1.515995s). The crash timing files' source/invalidation read counters only include returning refresh calls (not child reads or state snapshots); they are not total recovery acquisition cost and must not be used as a crash efficiency ratio. Clean metrics include all returning reads, setup, writes, receipts, close and file removal. No physical power measurements.

## Scope and follow-up

Trusted same-database single-consumer source protocol only. BEGIN IMMEDIATE prevents source writes during a refresh; there is no remote authority, multi-consumer concurrency, actual external outbox effect, or host-power-loss proof. Receipt lookup by stage is deliberately historical; it does not establish that the result is current. This experiment supports atomically acknowledged shared aggregates as a local building block. Prefer the dirty set where no event history or multi-consumer cursor is required; keep journal where audit/replay requires individual changes. Next use an actual versioned public source in the persistent worker, and separate current release from historical receipt replay, not more isolated synthetic optimization.

[Audit](audit.json), [clean timing](clean-timing.json), [repeat timing](repeat-timing.json), [crash timing](crash-timing.json), [dirty checks](dirty-checks.json), [journal checks](journal-checks.json). Raw deterministic receipt streams are omitted; every SHA-256 is in the audit.

```sh
python -m tools.x512_durable /tmp/x512-clean clean
python -m tools.x512_durable /tmp/x512-repeat clean
python -m tools.x512_durable /tmp/x512-crash crash
python -m tools.x512_audit /tmp/x512-clean /tmp/x512-repeat /tmp/x512-crash
python -m unittest discover -s tests -p test_x512_durable.py -v
```

Repository checks passed: 4,439 corpus records, preregistration, 61 pinned datasets, Markdown links, generated findings/frontier/site and diff. Both targeted tests passed; full pinned-dependency suite ran 546 tests, 545 passed and one optional test skipped. Full-suite fork emitted Python's multithreaded-fork warning; the standalone experiment is single-threaded, and production launch should use a fresh executable subprocess rather than fork a multithreaded agent process.
