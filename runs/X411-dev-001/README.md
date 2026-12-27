# X411 — admitted Rust fixture evaluator and fake model adapter

All seven frozen gates passed. Across 2,539 synthetic requests, the independently generated prefix-path oracle agreed on every result, phase, disposition, visited node ID, modeled call and unit count. Exact repeat matched byte-for-byte; all three corrupted audit records rejected. 88 static budget denials, 70 runtime budget stops, eight exact identity mismatches, six adapter mismatches, one admitted unsupported shape, two input errors and two fake-model errors. Eight traces reached Completed, five stopped in UnknownEffect and seven in ReceiptChecked. 1,915 Waiting states include holds and budget stops; Waiting is not completed work. Three receipt/completion verification rejects. No non-Act reached mock execute in the full graph. X409 (302 cases, 6/6) and X410 (840 histories, 7,549 decisions, 6/6) regressions passed.

Reproduce with pinned Rust 1.101.0 and Python:
```sh
rustc --edition=2024 -O runtime/verified/src/bin/evaluate.rs -o /tmp/verified-eval
python tools/x411_evaluator_audit.py run /tmp/x411.jsonl
python tools/x411_evaluator_audit.py audit /tmp/x411.jsonl
```

This connects two validated graph shapes to the pure transition kernel; not a general interpreter. Fake adapter identity and fixture strings are not model hashes, actual token usage or authenticated facts. Each node charges one modeled unit and each non-pure node plus fake model call charges one modeled call. A cap can stop a trace before reconciliation or before administrative termination; no provider effect or durable reservation exists. No actual permissions, network, real models, persistence, theorem or performance claim. The next step is to add durable typed state and integrated budget/receipt persistence ahead of actual provider gateway simulation. Make any serialized binding exact across process boundaries and reserve recovery capacity explicitly.

[Protocol](../../docs/verified-runtime-evaluator.md) · [Implementation](../../runtime/verified/src/evaluator.rs) · [Independent audit](../../tools/x411_evaluator_audit.py) · [Spec](../../docs/verified-compound-ai-spec.md)
