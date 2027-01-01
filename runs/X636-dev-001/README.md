# X636 — typed effect policy and bounded scheduler

[Protocol](../../docs/typed-effect-transition-proving-ground.md) frozen at `351f851308fbbf798532ce5f76fb822ba3be0c0f`. [Machine receipt](receipt.json). Six local Python gates passed; all 1,152 finite decision cases matched an independent truth table; all 288 malformed pending-evidence controls held. The scheduler explored reachable states to closure for one logical key and at most two attempts, with independent read/write revocation and a revision change.

| Policy | Reachable states | Edges | Release states | Counterexample |
|---|---:|---:|---:|---|
| Reference | 72 | 136 | 16 | None in bound |
| Absence-based retry | 136 | 314 | 32 | Retry before termination; duplicate effect |
| No endpoint fence | 72 | 148 | 16 | Stale commit |
| No read grant | 72 | 140 | 16 | Unauthorized release |
| No authenticated evidence | 200 | 482 | 96 | Invalid release/retry; duplicate effect |

Concrete witnesses are preserved in the machine receipt; all four mutants fail. Four focused regressions pass. The existing Rust crate now contains the corresponding pure decision function, but **Rust was not compiled or executed**: neither rustc nor cargo is available on this worker. Do not treat Python decision correspondence or finite-state enumeration as Rust verification, real endpoint authentication, or distributed revocation guarantees. The endpoint must atomically enforce its authorization fence; attempts must be durably and uniquely reserved outside the pure function.

Next: compare the compiled Rust policy against the same complete decision table on the pinned toolchain, then add formal transition/refinement checks. The runtime remains a fixture, not an operational tool gateway.
