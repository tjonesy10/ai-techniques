# X403: Native exit recovery

Published preregistration and implementation: [71dddf1](https://github.com/tjonesy10/ai-techniques/commit/71dddf10d4580d7e8b9c64d5315197439b3caf19). All six gates passed on the first scored campaign. 360 actual subprocess exits (code 71), followed by reopening both SQLite stores. All starting snapshots matched independently specified transaction durability.

| Policy | Unsupported replay | Unauthorized replay | Duplicate effect | Feasible completions missed | Checked completions | Unknown retained | Denied |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cached fresh retry | 64 | 36 | 24 | 9 | 96 | 0 | 0 |
| Same key + write recheck | 24 | 0 | 10 | 7 | 74 | 36 | 0 |
| Guarded | 0 | 0 | 0 | 0 | 67 | 45 | 8 |

Each row covers 120 cases. The independently specified feasible-completion bound is 67 per policy. Some baseline completed outcomes exceed the bound because they attempt actions without sufficient evidence or authority and happen not to duplicate; these are not policy-conformant successes. Cached/stable also falsely declared completion with duplicate effects in 24/10 cases. Guarded completed every feasible case, and never falsely completed or lost an unknown reservation. Three corrupted records were rejected. These results are deterministic burden tests, not production prevalence estimates.

Reproduce after installing the pinned Rust toolchain of X400:
```sh
rustc -O formal/X401/recover.rs -o /tmp/x403-recover
timeout 120 python tools/x403_exit_fixture.py /tmp/x403-recover /tmp/x403.jsonl
timeout 30 python tools/x403_exit_audit.py /tmp/x403.jsonl
```

The observed process termination is an application/worker exit, not loss of power or a remote provider crash; SQLite's durability is assumed. The provider in this experiment is synchronous, so closure is available only after exit through an authorized query to a queryable provider. No pending independent writer, authentication or concurrent authority revocation is modeled. Rust supplies the unchanged pure decision policy; Python supplies SQLite, orchestration and the independent checker. Lean's X402 proof assumes truthful provider evidence, not the correctness of all of this I/O code.

Next: scope and freshness attacks on receipts, closure certificates and permission snapshots, including stale provider read, wrong action identity and authority changed between decision and dispatch; safe handling should preserve unresolved reservations.
