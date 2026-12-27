# X376: Fencing and atomic receipts under formal verification

Protocol and threshold frozen before checking: [protocol](../../docs/formal-fencing-protocol.md). Initial implementation commit 165d0df73ed40ef2d76487b5da591925723cfcf2. Official TLC 1.8.0 JAR SHA256 660e7b331afbf57249801377f8352d12d953c838bf94e1dedd6b4c42bc6766c8; official Lean 4.37.1 archive SHA256 dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1, binary reports 6be762c4573d467cf3159beda61a8e74cc269a36. Java 21.0.13.1. No model inference or external actions.

| Config | Status | Generated/distinct | Interpretation |
|---|---:|---:|---|
| good2 | 0 | 55/45 | No errors, fully explored |
| good3 | 0 | 167/129 | No errors, fully explored |
| stale | 12 | 21/17 partial | NoStale counterexample; stale owner after expiry |
| split | 12 | 9/8 partial | AtomicReceipt counterexample |
| Lean initial | 1 | — | Proof tactic did not finish; negative failed import, not meaningful |
| Lean corrected | 0 | 3/3 theorems | Each depends only on standard propext; no sorryAx |
| Lean corrected negative | 1 | — | decide evaluates unchanged concrete proposition false, actual proof error |

The first Lean proof tactic left an unresolved equality/eligibility goal. Preserved [original output](initial/README.md), corrected **only the proof tactic**, not the theorem statements, function, requirements, TLA+ model, or threshold, in frozen correction commit f78abd2abe89b277c7c949ffe18cfbea44b20da0. Rechecked Lean with the same pinned toolchain and unchanged negative proposition. Initial full gate failed; corrected check passes all specified obligations. This is deliberately transparent proof iteration, not a first-pass success or independent novel replication.

## Reproduce

Copy [formal files](../../formal/X376/Fence.tla) to a disposable directory. Download pinned official releases from [TLA+](https://github.com/tlaplus/tlaplus/releases/tag/v1.8.0) and [Lean](https://github.com/leanprover/lean4/releases/tag/v4.37.1), verify hashes, extract Lean. In disposable directory:

```sh
for c in good2 good3 stale split; do
  timeout 60 java -Xmx512m -cp /path/to/tla2tools.jar tlc2.TLC -workers 1 -config "$c.cfg" Fence.tla
done
timeout 60 /path/to/lean -o Fence.olean Fence.lean
LEAN_PATH="$PWD" timeout 60 /path/to/lean Negative.lean
```

Each negative command must exit nonzero for the designated invariant or false theorem, not a parser or import error. Review full [good2](initial/good2.log), [good3](initial/good3.log), [stale](initial/stale.log), [split](initial/split.log), [Lean positive](lean-positive-corrected.log), [Lean negative](lean-negative-corrected.log). First pass does not count as passing.

## Scope

A finite two-worker protocol with epochs bounded to 2/3; one publish and no claim after effect. TLA+ explores atomic modeled actions (not arbitrary hardware/crash persistence). Lean proves accepted local transition eligibility and equal effect/receipt, stale rejection and no second accepted publication from its output for arbitrary input values. Only theorem statements and definitions are proven; no unbounded temporal proof, liveness, production implementation correspondence, authentication, file I/O or distributed guarantee. Follow with actual Git release protocol and adversarial trace conformance, not claims of an already verified software factory.
