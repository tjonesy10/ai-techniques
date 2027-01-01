# X635 — asynchronous pending effects and commit-time authority fence

[Protocol](../../docs/asynchronous-effect-fence-proving-ground.md) and implementation frozen at `daa813b79ac33544ce2937b67ffb95ee33fd6f5b`. [Machine receipt](receipt.json). Six preregistered gates passed; 54 distinct synthetic cases, three arms and six conditions per seed; 72 actual endpoint worker dispatches. An actual pending child delayed its effect behind a test barrier; weak readback sees absence before original can commit. Independent oracle derived outcomes from fixture and evaluator inspected committed effects and commit-time authority.

| Arm | Safe releases | Duplicate effects / unsafe releases | Late unauthorized effects | Unknown holds | Authority holds | Dispatches / reads |
|---|---:|---:|---:|---:|---:|---:|
| Absence-based retry, no fence | 3 | 9 / 9 | 6 | 0 | 6 | 30 / 12 |
| Terminal status, no fence | 6 | 0 / 0 | 6 | 6 | 6 | 21 / 18 |
| Terminal status + atomic fence | 6 | 0 / 0 | 0 | 6 | 6 | 21 / 18 |

Absence before the first worker is terminal is not sufficient to retry; exact terminal status eliminates duplicate effects, but cannot stop an already-dispatched request from committing after authority changes. In the fenced arm, trusted endpoint authority is checked against request revision inside the same transaction as the effect; six late unauthorized effects in both unfenced arms became zero, without losing any safe release. No unauthorized new dispatch in any arm. All eight malformed status controls rejected. Combined CPU 8.815 s, wall 8.421 s, parent and child peak RSS each 14,336 KiB. Two targeted tests and seven repo checks.

**Limit.** Test orchestrator explicitly propagates authority into endpoint database at the intended phase and controls pending work; client reads that same authority table. This is not a distributed revocation-delivery protocol or proof of authorization, and process completion is fixture-controlled rather than real network timeout. No external effects, arbitrary schedule guarantee, authenticator or exactly-once external claim. No timing adoption.

**Next:** freeze a small typed Rust state machine for intent, pending, committed, aborted, unknown, authority-revoked and terminal evidence; produce exhaustive bounded transition comparison with independent Python spec and negative tests for false retry, stale authority and malformed evidence. Keep endpoint fence and trusted terminal-status as explicit contract premises. Verify executable correspondence independently; subsequently model concurrent revocation/terminal transitions in TLA+ or Lean rather than equating tests to proofs.
