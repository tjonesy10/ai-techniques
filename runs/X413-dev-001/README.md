# X413 — durable mock effect gateway after Rust admission

All six frozen gates passed. In 120 fresh local/provider database pairs and 360 adapter invocations, every reopened state, scoped row payload, outcome and modeled reservation matched the independent oracle. There were 14 actual abrupt exits (six after intent, four after provider transaction, four after settlement). Of 24 eligible histories, 21 ended with one exact provider effect, 20 with a local settlement; two historical settlements remained but were not returned as settled after read revocation. Retry responses: 18 settled, four hold-read, two hold-write. All 72 missing/verifier/approval histories and 24 zero-cap histories had zero intent, effect or settlement. No duplicated reservation/effect or unsupported settlement. Repeating each recovery preserved the projection. Three deliberately corrupted audit records rejected. X412 (144 cases, six gates) and X411 (2,539 cases, seven gates) rerun successfully.

Reproduce:
```sh
rustc --edition=2024 -O runtime/verified/src/bin/evaluate.rs -o /tmp/verified-eval
python tools/x413_effect_gateway_audit.py run /tmp/x413.jsonl
python tools/x413_effect_gateway_audit.py audit /tmp/x413.jsonl
```

Actual Rust admission/evaluation now feeds a transitional Python/SQLite path with separate provider authority, exact scoped effect, reservation and local settlement. All effects are **local mock rows**. An eligible trace stops at Approved, not simulated Completed; fixture approval alone cannot dispatch. The local provider's permanent unique key and atomic current-grant transaction are assumptions of this fixture, not guarantees for arbitrary APIs. No independent cryptographic receipt, actual concurrent revocation between provider read and local settlement, native Rust DB, multi-run contention, real output acceptance, general budget or theorem. Reservation remains consumed in held states. Next test multiple scoped run keys under one shared cap and real overlapping contention; add non-deduplicating/opaque providers with explicit unknown-state recovery, and integrate independent local final acceptance.

[Protocol](../../docs/verified-runtime-effect-gateway.md) · [Gateway](../../runtime/verified/adapters/effect_fixture.py) · [Audit](../../tools/x413_effect_gateway_audit.py)
