# X406 — formal provider-side generation fence

[Frozen protocol](../../docs/formal-provider-fence.md). Initial freeze `8df6a24ac036c969baa7dd771cb6562c9713fa80`; the first Lean compile failed (layout and unreduced String equality in proof tactics); [initial errors](first-compile.log) retained. Syntax/proof repair `1e47aa3d8334ee91e784d4af08a9f3e8e455313d` was published before enumeration. No proposition, metric, transition rule, historical comparison or threshold changed.

All three gates pass after repair. Lean 4.37.1 checks eight theorems, including induction over arbitrary lists of abstract operations: a valid state retains at most one effect, all receipts record a grant at insertion, and no commit can occur without current grant. Existing receipt settles even after revocation; denied recovery leaves state unchanged; a nonzero generation makes generation-zero predecessor state changes impossible; authorization reassignment preserves receipts. A concrete checked counterexample shows denied recovery followed by reauthorization and predecessor commit, so denial cannot imply task closure.

All 216 operation results and full snapshots (72 previously measured X405 fenced scenarios) exactly match the Lean enumeration; three corrupt traces were rejected. The proof relies on standard Lean axioms only (propext, Classical.choice, Quot.sound); no sorryAx. The audit is historical correspondence, not held-out prediction or formal verification of actual Rust/SQLite execution. Assumes an atomic transition and authentic historical receipts; no distributed protocol, external API guarantee, power or performance claim.

Reproduce from repo root with pinned Lean 4.37.1 (see [protocol](../../docs/formal-provider-fence.md)):

```sh
cd formal/X406
timeout 60s lean -o Provider.olean Provider.lean > /tmp/x406-proof.log
LEAN_PATH=. timeout 60s lean --run Enumerate.lean > /tmp/x406-events.txt
cd ../..
timeout 30s python tools/x406_provider_lean_audit.py runs/X405-dev-001/receipts.jsonl /tmp/x406-events.txt /tmp/x406-proof.log
```

[Metrics](metrics.json), [proof log](proofs.log), [enumerated events](events.txt). Next test actual overlapping lock acquisition and process exits with independent provider workers.
