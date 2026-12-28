# X414 — persistent shared effect cap under actual overlapping processes

All six frozen gates passed. In 36 fresh database pairs, two real workers per pair competed for the same SQLite write lock; the second observed SQLITE_BUSY 36 times while the first held the reservation transaction. 18 abrupt process exits reached the three specified boundaries. The independent set oracle matched every first exit, returned state, exact reopened scoped payload, reservation, provider effect, settlement and replay. All 36 later mismatched caps were rejected without changing the effect projection, 72 UPDATE/DELETE attempts against the immutable cap were rejected, and all three corrupted audit records were rejected. After recovery there were 32 distinct exact effect rows and matching settlements across all histories. No pool exceeded its configured bound. Duplicate exact keys charged one unit; different scoped keys competed for the same local pool.

Reproduce:
```sh
rustc --edition=2024 -O runtime/verified/src/bin/evaluate.rs -o /tmp/verified-eval
python tools/x414_shared_cap_audit.py run /tmp/x414.jsonl
python tools/x414_shared_cap_audit.py audit /tmp/x414.jsonl
```

The pool persists in the trusted local SQLite DB, and the cap is trusted fixture configuration. The adapter serializes reservation checks and inserts; the mocked provider owns its separate authority and effect transaction. The Rust evaluator is real but the DB bridge remains Python. The hook exists solely to force actual contention in this experiment. No distributed budget, arbitrary provider, paid charge, actual energy, independent cryptographic receipt, power loss, native Rust DB or adversarial DB administrator claim. No refund, and the legacy migration refusal has not been separately tested. Next test provider calls without permanent deduplication/readback, concurrent grant revocation during reconciliation, and independent external output acceptance.

[Protocol](../../docs/verified-runtime-shared-cap.md) · [Gateway](../../runtime/verified/adapters/effect_fixture.py) · [Audit](../../tools/x414_shared_cap_audit.py)

X413 (120 cases, 6/6), X412 (144, 6/6), and X411 (2,539, 7/7) regressions reran successfully.
