# X435 — authenticated receipt settlement under faults

**Six of six gates passed.** Frozen remote commit `336f650687117f86943f8efe7c44a4a8204a88cc`, [registered protocol](../../docs/verified-runtime-signed-receipts.md). Actual Rust receipt gate from X434, Python HMAC-SHA256 with public fixture keys, two real local SQLite databases per history (provider and local). Independent evaluator derives canonical expected tags from raw hashlib without calling the adapter and compares full outputs and durable state.

| Check | Result |
|---|---:|
| Fresh authority/receipt/previous-settlement histories | 64/64 |
| Abrupt process exits (after durable commit, before returning) | 4/4 |
| Revocation/lock order histories | 4/4, 2 actual SQLITE_BUSY |
| Faulty gate executables rejected, valid retry recovers | 5/5 |
| Actual SQL update/delete attempts rejected | 6/6 |
| Repeat / corruptions | exact repeat, 3/3 rejected |

All 78 histories match in both executions. Public fixture HMAC tags, source-observed exact identity and current grant all matter. A valid competing effect can become the first observed settlement before another receipt is known; after settlement it conflicts and cannot overwrite the original. This is not evidence of exactly-once provider execution. Revocation before the decision blocks exposure; a competing writer inside the provider lock cannot change authority before local commit; later revocation denies resumed read. Four child processes really exited with status 93 and no receipt printed after local commit; the restarted caller checked fresh authority before releasing the existing record. The actual gate subprocess output must agree with the independent in-adapter predicate; empty, wrong, duplicated, failed, or falsely permissive outputs fail closed.

Both complete repetitions and three checker corruption tests took 1.375s wall, 0.613s parent CPU and 0.802s child CPU. Not a serving latency benchmark; local tmpfs, artificial test keys, no network or external effects. No claim of real-world authentication, production key management, formal refinement, remote authority atomicity or automatic exactly-once dispatch. X434's Lean proof remains limited to the abstract predicate. Next: add model-generated untrusted proposal envelopes to a distinct boundary, test authenticated state transitions through adapter exceptions and ambiguity rather than accepting model text as authority.

## Reproduce from repository root

```sh
mkdir -p /tmp/x434
rustc --edition=2024 -O --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o /tmp/x434/libverified_ir.rlib
rustc --edition=2024 -O runtime/verified/src/bin/receipt_gate.rs --extern verified_ir=/tmp/x434/libverified_ir.rlib -o /tmp/x434/gate
python3 -m tools.x435_authenticated_audit --gate /tmp/x434/gate --out /tmp/x435-repeat
```

The trace digest is `dbf9d070f8bbdb67287080dd8390a229ab4fcef53011b8388207231ef6391244`; timings vary.

Verification: 396 passing full-suite tests, 3,678 validated records and 52 pinned resources; preregistration, derived outputs, links and diff checks pass.
