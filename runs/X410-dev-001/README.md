# X410 — pure Rust onboarding transition kernel

All six frozen gates passed. The 840 deterministic synthetic histories exercised 7,549 decisions: 6,462 accepted transitions and 1,087 rejections. Every rejection code, phase and accepted-step counter exactly matched an independent Python prefix oracle. All nine rejection classes occurred; three deliberately altered audit rows failed validation. The normal eight-step reference completed; unknown effect cannot be cancelled, redispatched or completed without separate mock receipt and acceptance events. Binding mutations reject before state mutation. The previous X409 validation CLI was also recompiled and tested.

Reproduce with Rust 1.101.0 and Python:
```sh
rustc --edition=2024 -O runtime/verified/src/bin/simulate.rs -o /tmp/verified-sim
python tools/x410_transition_audit.py run /tmp/x410.jsonl
python tools/x410_transition_audit.py audit /tmp/x410.jsonl
```

The simulator takes synthetic command lines and has no I/O effects besides emitting trace receipts; it is not an actual workflow engine or authorization service. Mock grant/receipt booleans are untrusted public fixture labels, not authenticated evidence. No real provider calls, durable persistence, IR interpretation, formal theorem, general runtime performance or memory/power claim. Step limit bounds accepted transitions only. Waiting has no resume path yet; an exhausted budget holds pending uncertainty rather than erasing it. Subsequent work should integrate validated graph identity and bounded deterministic fake adapter; avoid constructing executable authority from public input booleans. Then join the scoped ledger/gateway with actual crash tests.

[Protocol](../../docs/verified-runtime-transition.md) · [Rust](../../runtime/verified/src/transition.rs) · [Independent audit](../../tools/x410_transition_audit.py) · [Specification](../../docs/verified-compound-ai-spec.md)
