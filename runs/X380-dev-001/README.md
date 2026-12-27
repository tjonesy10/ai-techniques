# X380: Multilayer cache provenance and hybrid state boundary

All preregistered gates passed on two fresh synthetic seeds. [Protocol](../../docs/looped-kv-multilayer-protocol.md), [fixture](../../benchmarks/looped-kv/x380-v1.json), [preregistration](preregistration.json). For 436 policies, 18,244 paired cache comparisons: slot-only key admits 3,396 incompatible cache pairs; writer-aware key admits none and misses none. All six native-prefix/deeper-read-only pairs match fully; all six terminal-overwrite pairs differ, as do all six with a depth-dependent persistent hybrid accumulator despite preserving native KV slots. Independent NumPy replay covers 472 complete cache, final hidden, and persistent-state outputs, and rejects a deliberately corrupted cached scalar. See [audit](audit.json).

This resolves the X379 single-layer negative: same-pass read affects a second layer's saved write, unlike the first layer's pre-read K,V. It also shows why Dory2.0-like hybrid state must be explicitly included in any prefix reuse scheme. Synthetic random attention blocks, not a trained model, serving latency, peak RAM, or measured energy. A compatible frozen checkpoint is still needed before adoption.

Raw output preserved as [gzip/base64](report.json.gz.b64): `base64 -d report.json.gz.b64 | gzip -d > /tmp/x380-report.json`.
