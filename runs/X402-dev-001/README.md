# X402 — formal recovery authorization

**All five preregistered gates passed on the first check.** Frozen implementation and protocol commit `8ccfcbbdcf8e3181e03cdb33d1e50ae70a690e9b`; Lean 4.37.1.

The kernel accepted six theorems: retries need current write authority and either closure evidence or live dedup; settlement needs receipt; denial needs closure and no write; unresolved state without replay permission holds; at most one eventual provider effect assuming sound evidence and the specified provider behavior; immediate completion is equivalent to declared eligibility under the same assumptions. Five proofs depend on standard `propext`; the effect-count proof also depends on standard `Classical.choice` and `Quot.sound`. No introduced axioms or `sorryAx`. False theorem claiming write authority alone permits replay fails because decide proves the proposition false.

The executable Lean table matches all twelve independent declarative authorization combinations and all 96 historical guarded Rust decision receipts. An altered decision is detected. New, stricter retrospective audit of all 288 X401 traces found **68 unsupported retry dispatches in cached policy, 27 in stable recheck, 0 in guarded**. This adds an admission-level obligation beyond observed duplicates or unauthorized write; it does not replace the frozen X401 scores.

Reproduce from repository root:

```sh
cd formal/X402
lean -o /tmp/Recovery.olean Recovery.lean
LEAN_PATH=/tmp lean Negative.lean # intended failure, exit 1
LEAN_PATH=/tmp lean --run Enumerate.lean >/tmp/x402-table.txt
cd ../..
python tools/x402_recovery_audit.py /tmp/x402-table.txt runs/X401-dev-001/receipts.jsonl
```

[Protocol](../../docs/formal-recovery-authorization.md) and retained logs/table. A theorem about the modeled provider is not a proof about actual provider contract fidelity or Rust. The decision table is finite correspondence, not a mechanized refinement of Rust. No end-to-end permission, persistence, concurrency, or network guarantee. Next test actual subprocess exits with independent durable truth, especially the boundary after provider commits and before app settlement. Add misbound/stale evidence and grant races in separate campaigns rather than silently weakening the assumptions.
