# X425 — Rust/Lean report eligibility boundary

[Protocol](../../docs/persistent-worker-formal-gate.md); initial frozen main `39b1293b92dcb58428e7b6e96618a1d57db86f14`. First Lean compile failed; [initial proof log](first-compile.log) retained. Proof-only repair `23440965242eb94ca4a73ed3753cc015285d6f79` published before enumeration; conjunction association and case split corrected, no proposition, decision rule, metric or acceptance change.

All registered gates passed after repair. Five Lean theorems compiled, with only propext and Classical.choice reported, no sorryAx: act iff a single known-scope spec and exact present source; two or more specs hold; unspecified scope holds; missing source holds; act implies bound source. For 1,536 admitted combinations (512 subsets × three source states), actual Lean and Rust output agree with independent Python oracle, including 12 Act and 1,524 Hold. Seven invalid CLI inputs failed closed with no output. Audit 0.01736 wall s and 0.00789 parent CPU s (subprocess CPU not counted, no performance claim).

Rust 1.101.0 and std verified against X400 pinned SHA-256; Lean 4.37.1 official asset verified SHA-256 dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1, compiler commit 6be762c4573d467cf3159beda61a8e74cc269a36. These toolchains were actually restored on the disposable host. No paid compute.

This is a pure trusted-current-spec gate; it assumes normalized, authenticated projection and actual source authority, not raw history, DDL, SQL execution, memory, delivery, or Rust implementation refinement. Rust accepts positive u64 source revisions, Lean allows Nat. No full persistent worker uses the new Rust gate yet. Next W3 integrate into SQLite transaction, compare full X423 trace including retries and actual crashes; extend proof to revision projection and final receipt acceptance.

Reproduce with pinned toolchains on PATH:
```sh
mkdir -p /tmp/x425
(cd formal/X425 && lean -o /tmp/x425/Analytics.olean Analytics.lean)
(cd formal/X425 && LEAN_PATH=/tmp/x425 lean --run Enumerate.lean > /tmp/x425/lean.tsv)
rustc --edition=2024 --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o /tmp/x425/libverified_ir.rlib
rustc --edition=2024 runtime/verified/src/bin/analytics_gate.rs --extern verified_ir=/tmp/x425/libverified_ir.rlib -o /tmp/x425/gate
python tools/x425_analytics_gate_audit.py /tmp/x425/lean.tsv /tmp/x425/gate
```
