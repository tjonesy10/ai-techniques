# X642 — split provider and consumer publication

Actual Rust evaluator and gate on pinned Rust 1.101.0 CPU CI. All 45 frozen two-store scenarios passed: 45 reservations, 39 synthetic provider effects, 21 consumer publications, 24 cases with no publication and zero provider-local releases. Nine actual process exits (before consumer commit, after consumer commit, and after commit followed by read revocation) recovered or held as specified. Three two-process contests produced one first publication and one replay, not two committed rows. Replay after revocation held, while the historical authorized publication remained durable.

The [CI run](https://github.com/tjonesy10/ai-techniques/actions/runs/53170049862) passed 1,152 Rust policy rows and 129 prior integration cases, with exact independent comparison to the local X639 Python rows and prior X640/X641 compiled rows.

These are two local databases, not a network protocol: safety depends on the provider write transaction spanning the local consumer commit and fixed trusted provisioning. There are no real operations, production keys, distributed authorization or exactly-once network delivery guarantees. No performance adoption. Next test revocation interleaving and unavailable authority explicitly, then consider a precisely specified remote contract.

See [protocol](../../docs/split-generation-release.md) and [receipt](receipt.json).
