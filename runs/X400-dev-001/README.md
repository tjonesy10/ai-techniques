# X400 — Rust checked ledger correspondence

**Result: 5/5 preregistered gates passed on the first compilation and run.** The frozen implementation commit is `dba3ebfab49377d7c3394cf9a38f27eb28f8e1f8`. Rust 1.101.0, x86_64, no external dependencies.

- Normal: 4,536 of 4,536 transition lines independently reconstructed; byte-exact SHA256 match to actual historical Lean X399 output (`be8dadd17f59608723d548fa331e0962f6d2e73612099a26ef4409b0d1304a40`). 1,738 fresh accepts, 430 equal retries, 860 conflicts, 1,508 over-cap rejects.
- Edge: 6,144 of 6,144 transition lines matched arbitrary-precision Python oracle. 2,360 fresh accepts, 400 equal retries, 1,200 conflicts, 1,874 ordinary cap rejects, 310 arithmetic-overflow rejects. Equal digest `ef2c49b38efb3eba70bc6169422e8ed3bc56594f2a57eaf7f856162d45400221`.
- All three manipulated output fields detected; six bad numeric/format inputs returned error without a decision. Compiler and audit exit 0.

Reproduce from repository root with pinned Rust distribution per [protocol](../../docs/rust-ledger-correspondence.md):

```sh
rustc --edition=2024 -O formal/X400/ledger.rs -o /tmp/x400-ledger
python tools/x400_rust_ledger_audit.py /tmp/x400-ledger
```

Exact comparison with the previously proved Lean model is finite executable evidence, not an implementation refinement proof. No claim about arbitrary malformed preexisting state, persistence, same-ID concurrency, cryptographic authority, true provider spend, latency, or power. The next test should preserve the exact local state transition while separately modeling the provider-visible effect and durable observation: acknowledgement loss, revocation, delayed commitment, expired dedup and read-only reconciliation. Keep unknown outcomes reserved.
