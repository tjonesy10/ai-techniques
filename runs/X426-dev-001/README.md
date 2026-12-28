# X426 — Rust gate integrated in actual SQLite transaction

[Protocol](../../docs/persistent-worker-kernel-integration.md), frozen commit `f6d39c977de655d36969f2db341d14f9f0177d49`. Actual X425 Rust binary, pinned Rust 1.101.0. The new Python adapter batches current requirement/source projections into one kernel process per newly processed day, compares its answer to the Python reference, and closes the transaction on disagreement. No model calls or external effects.

All registered gates passed: 84/84 decisions, 48 verified local report receipts, 24 reuses, 12 necessary asks, 28 retries, four actual process exits before commit, four conflicting day retries, four deliberate independent-audit corruptions. Both kernel campaigns produce byte-identical traces to the original X423 trace. Five simulated faulty kernel executables failed closed and left no new state, then valid retry succeeded; repeated twice. No authority granted by malformed or misbound kernel replies.

Campaign 3.985s wall, 3.906s child CPU, 0.098s parent CPU, 14,208 KiB max child RSS. Includes ten additional fault/retry subprocesses vs X423; not matched speed comparison. Lean correctness applies exclusively to the abstract eligibility predicate, not the Python transaction, SQL, executable identity or external effects. Dual classifier used here for correspondence and fail-closed defense; no claim of a Rust speedup.

Reproduce using X425 compile commands:
```sh
python -m tools.x426_worker_kernel /tmp/new-trace.json /tmp/x425/gate
python -m tools.x423_persistent_worker_audit /tmp/new-trace.json
base64 -d runs/X423-dev-001/trace.json.gz.b64 | gzip -d > /tmp/original-trace.json
cmp /tmp/new-trace.json /tmp/original-trace.json
```
