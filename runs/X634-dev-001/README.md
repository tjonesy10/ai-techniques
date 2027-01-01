# X634 — independent tool effect domain and lost acknowledgement reconciliation

[Protocol](../../docs/effect-reconciliation-proving-ground.md), implementation and tests frozen at `a9146cd8f038df50ee3292994348835dea6e5c81`. [Machine receipt](receipt.json). Six preregistered gates passed; 144 synthetic cases (72 per policy), 72 actual child-process exits (36 per policy) before or after independent endpoint commit. Client reopened its own durable ledger and independent evaluator inspected endpoint effects. Both policies matched all 72 expected decisions/counts, including intentionally unsafe retry outcomes.

| Arm | Safe releases | Duplicate effects / unsafe releases | Unknown holds | Authority holds | Bad receipt holds | Effect calls | Read calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| Authority-checked blind retry | 21 | 6 / 6 | 0 | 36 | 9 | 81 | 0 |
| Endpoint-aware guard | 21 | 0 / 0 | 6 | 36 | 9 | 72 | 6 |

Both arms have 21 correct released outcomes. The extra six releases for retry are false success with duplicated effects, not additional successful work. Guard holds without observation in six blind cases (three effects absent, three already committed). Keyed retry protects both arms; readback avoids duplication with three fewer effect calls but six added read calls. Neither dispatches under revoked/stale authority in these fixtures. Nine controls detected, including distinct payload reuse of same key, malformed receipt, stale revision and denied dispatch. Combined CPU 19.231 s, wall 19.262 s; parent/child peak RSS 14,336 KiB each. Two targeted tests and seven repository checks.

**Limit.** Endpoint is local, trusted and deterministic; readback checks committed effects only after original child has terminated. Absence while a real remote operation remains in flight is not proof of non-execution. Authority changes deliberately occur between phases, not concurrently during dispatch. No actual external calls, no live credentials, no remote exactly-once/liveness proof, no client process crash (reopen only) or power failure. Key semantics and authenticity assumed; locally authored evaluator knows ground truth. No production adoption.

**Next:** make delayed effect / stale readback explicit in a local asynchronous endpoint; compare unsafe absence-based retry with durable quiescence/authoritative terminal-status or key-based reconciliation. Inject permission revision race before actual commit and require endpoint-side fencing or hold. Then translate the stable contract into small Rust state machine and TLA+/Lean obligations. Keep [mcpfs review](../../docs/verified-compound-ai-competitive-landscape.md) transport facts separate from effect authorization.
