# X412 — scoped SQLite receipt bridge for the Rust fixture evaluator

All six frozen gates passed. Across 144 fresh SQLite databases and 432 adapter process invocations, all 96 injected abrupt exits behaved as expected: 48 before commit left no receipt; 48 immediately after commit retained the receipt despite losing the acknowledgment. Exact retry after precommit exit wrote the trace anew; exact retry after postcommit exit returned the archived trace. Final retries: 18 replay, 54 conflict (changed graph, proposal or adapter), and 72 fresh independent keys (tenant, scope, revision or run ID). Each reopened receipt's exact input, trace, individual modeled charges and per-database sum matched the independent scoped transaction/prefix oracle. All 288 SQL UPDATE/DELETE attempts rejected by application triggers; offline audit rejected three damaged result records. X411 regression (2,539 cases, 7/7 gates) passed.

Reproduce:
```sh
rustc --edition=2024 -O runtime/verified/src/bin/evaluate.rs -o /tmp/verified-eval
python tools/x412_journal_audit.py run /tmp/x412.jsonl
python tools/x412_journal_audit.py audit /tmp/x412.jsonl
```

Actual Rust executable integrated through a transitional **Python/SQLite** adapter. This is a completed pure trace plus cost receipt transaction, not a native Rust database, per-node durable work or real provider. No grant, approval or mock completion becomes external authority. Historical trace replay must not trigger fresh writes. The executable digest is checked on storage/replay but binary replacement was not independently exercised; DB and local executable are trusted. There were no concurrent writers, filesystem power failures, authentic receipts, aggregate reservations, actual cost metering or Lean proof; modeled charge totals exclude duplicated pure execution after aborted transactions. Next implement proper durable effect intent/reservation and independent provider observation, preserving unknown state and scoped identities. [Protocol](../../docs/verified-runtime-journal.md) · [Adapter](../../runtime/verified/adapters/sqlite_fixture.py) · [Audit](../../tools/x412_journal_audit.py)
