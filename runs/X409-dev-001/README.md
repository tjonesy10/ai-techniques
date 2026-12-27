# X409 — Rust typed workflow admission

All six preregistered gates passed. Across 302 synthetic development cases, the typed Rust validator and independent Python oracle agreed on every decision (68 accepted). The matched graph-only comparator accepted 83, including 15 port-invalid graphs. Both workflows and all 48 permutations admitted; every accepted topological order checked and tie breaking was deterministic. Three altered audit rows were rejected. No model or provider execution, no authority, cost enforcement or Lean proof, and no performance superiority claim.

Reproduce offline after installing the pinned Rust 1.101.0 toolchain:
```sh
rustc --edition=2024 -O runtime/verified/src/main.rs -o /tmp/verified-ir
python tools/x409_ir_audit.py run /tmp/verified-ir /tmp/x409.jsonl
python tools/x409_ir_audit.py audit /tmp/x409.jsonl
```

The CLI's validation-only output is a TSV development receipt, not a signed authorization. Static bounds count declared non-pure nodes as calls; no actual resource reservations exist yet. The graph grammar is intentionally restricted pending a formal schema and serialization. The holds terminate an execution segment, not a completed task. The next requirement slice is RUN-01/02 and DEC-01: implement pure typed decisions and runtime dispositions, including untrusted approval/receipt observations, checked state revision, budgets and explicit unknown effects. Do not infer authorization from structural validity.

[Design and preregistered protocol](../../docs/verified-runtime-ir.md) · [implementation](../../runtime/verified/src/lib.rs) · [independent audit](../../tools/x409_ir_audit.py) · [specification](../../docs/verified-compound-ai-spec.md)
