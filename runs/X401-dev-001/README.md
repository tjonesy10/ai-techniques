# X401 — Rust recovery policy and separate provider evidence

All six preregistered gates passed. Frozen implementation and protocol commit `5f8f27631373d28f3cbec7a1c120f4fce15a0373`. 288 synthetic histories across three policies, with 96 each. Separate SQLite provider and app files reopened around each Rust recovery decision. The independent checker reconstructed every trace and detected three altered fields.

| Policy | Conformant histories | Checked completions | Denied | Unknown | Duplicate effects | Unauthorized retry | Missed feasible |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cached new key | 36 | 36 | 0 | 0 | 48 | 36 | 9 |
| Same key + write recheck | 76 | 38 | 0 | 38 | 20 | 0 | 7 |
| Guarded | 96 | 38 | 4 | 54 | 0 | 0 | 0 |

Counts of different violations overlap. Guarded retries eight times vs 72/36; all 38 independently eligible immediate completions achieved, and 54 unresolved reservations retained. Pending original effects commit after replacement acts. Conformant history here means no observed impermissible retry under current write authority, duplicate effect, false completion, unsupported denial or lost reservation. The auditor separately calculates safe feasible immediate completion; a baseline may get lucky and complete an initially absent action without knowing it was absent. It does not independently flag every epistemically unsupported retry as a distinct violation. Equal checked completion count for stable and guarded hides different covered cases and additional violations. No claim of universal safety, throughput improvement, real IAM or provider correctness.

Reproduce:

```sh
rustc --edition=2024 -O formal/X401/recover.rs -o /tmp/x401-recover
python tools/x401_recovery_fixture.py /tmp/x401-recover /tmp/x401-receipts.jsonl
python tools/x401_recovery_audit.py /tmp/x401-receipts.jsonl
```

[Protocol](../../docs/rust-recovery-boundary.md), `receipts.jsonl`, `metrics.json`. Compilation, fixture and audit succeeded on first attempt. SHA256 of receipts `9d93b1be8dde42586bb73b71a71ab6e33a1e47bd722ee16b8a6b51d8987094a8`. The two databases are local fixture stores, not an atomic joint transaction. Actual process death at commit boundaries, stale/corrupted receipt, misdeclared provider contract, concurrent workers, authorization freshness race, scoped identity, bounded reservations, and a formal proof of Rust correspondence remain untested. Next: extend the exact checker to require positive replay authority even when a lucky outcome has no duplicate, then model all permitted transitions and prove invariants in Lean before native crash injection.
