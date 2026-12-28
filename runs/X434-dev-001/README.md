# X434 — current read and authenticated receipt binding

**Six of six gates pass.** Frozen remote commit `7208352ce442d229514cc26a6393e83aa6514a3b`, [protocol](../../docs/verified-runtime-authenticated-gate.md). Rust 1.101.0 official compiler/std archived digests and Lean 4.37.1 official archive digest verified before use. All six actual Lean statements compiled on first attempt, only `propext` axioms, no `sorryAx`, no introduced axioms.

| Finite decisions | Count |
|---|---:|
| Current read holds | 16,128 |
| Invalid evidence | 252 |
| Conflicts | 2 |
| First receipt | 1 |
| Identical replay | 1 |
| Total | 16,384 |

All 16,384 actual Rust and Lean decisions match independent bitmask oracle exactly, including priority and coverage. This intentionally exhaustive binary-mismatch grid is heavily imbalanced, not a performance estimate or acceptance rate on realistic workloads. Eleven malformed CLI inputs return nonzero with no output. Three deliberately manipulated Lean sequences fail the independent comparator. Second Lean enumeration byte-identical; Rust output and decisions independently rerun match digests. Initial audit wall .1561s, child CPU .0443s and peak RSS 24,548KiB; compile, tooling restore, Lean enumeration excluded from these numbers, no latency/security claim.

Exact current grant binds actor/scope/key/revision; receipt binds provider/scope/key/32-byte digest/effect identity, requires authentication supplied by a trusted adapter; conflicting prior immutable identity holds. Lean proves these properties only for its abstract typed model (Nat equality), not Rust refinement, cryptography, or authority snapshot fidelity. CLI is a trusted development boundary, not a public API. No actual authenticated signature or SQLite receipt/caller was involved yet. No real external effect, no paid resources or energy measurement.

Next: integrate the gate into a provider-first SQLite transaction and HMAC-authenticated synthetic receipt adapter, test revocation, cross-scope collisions, forged signatures, conflicting IDs, process exits, and malformed gate responses. Independent audit must score exact receipt and visibility, not just predicate correspondence.

## Reproduce

```sh
mkdir -p /tmp/x434
(cd formal/X434 && lean -o /tmp/x434/Receipt.olean Receipt.lean)
(cd formal/X434 && LEAN_PATH=/tmp/x434 lean --run Enumerate.lean >/tmp/x434/lean.tsv)
rustc --edition=2024 -O --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o /tmp/x434/libverified_ir.rlib
rustc --edition=2024 -O runtime/verified/src/bin/receipt_gate.rs --extern verified_ir=/tmp/x434/libverified_ir.rlib -o /tmp/x434/gate
python3 tools/x434_receipt_audit.py /tmp/x434/lean.tsv /tmp/x434/gate /tmp/x434/metrics.json
```

Verification: two targeted tests and 394 full-suite tests pass; corpus 3,675 records, 52 pinned dataset resources; preregistration, internal links, derived outputs and diff valid.
