# X604: exact public source-only admission

[Protocol](../../docs/causalds-ate-source-admission.md) and original acquisition frozen at `08af9ed6253c72d896ebd0393ed4433b30f0e745`. Initial attempt rejected the authentic serialized selection before any story/schema/tasks acquisition: JSON keys in `prior_hashes` were strings whereas X603's in-memory verifier expected integers. Corrected only serialization normalization at `bae41625d2a68a74a5ad0b8d472dd899087d3ca8` before reading source content; no cohort, metrics or threshold changes. Initial setup also found `/usr/bin/time` unavailable; used Python monotonic/process clocks. Separate failed initial attempt timing not instrumented, so successful-run timings are not total project cost.

All six frozen gates passed: exact selection recomputation; 13 verified public blobs; four exact matching contracts in selected order; four local-only source projections with digests; all 15 corruption controls denied; byte-identical manifest replay. Successful acquisition plus audits: 24.738 wall s, 0.468 CPU s (cached tree and exam). Two focused regression tests passed. No model execution, source interpretation, label transport, or reference scoring. The public exam had previously been transported as a whole. Manifest includes no story text or task answer. No model quality, speedup, causal conclusion or operational authorization claim.

Next: preregister bounded source-only manual graph/role/measurement interpretation and dispatch on these exact four local projections, before inspecting their content or references; quarantine unsupported or unsafe content without replacement. Use the existing X601 dispatcher and exact independent backdoor oracle. Freeze proposals and outputs before subsequent reference-only grading. The public `all_minimal_adjustment_sets` output uses minimum cardinality, not merely inclusion-minimal sets; inspect the exact public contract. Preserve HOLD for non-backdoor/unsupported tasks. No model retry or changes based on evaluator labels.

## Reproduce

    python -m tools.x604_inputs /tmp/x604-source > /tmp/x604-replay.json
    cmp /tmp/x604-replay.json runs/X604-dev-001/manifest.json
    python -m unittest discover -s tests -p test_x604_inputs.py

[Source manifest](manifest.json), SHA256 `d7f5bd829df38bd95cd2d6a9ddc665346b178db83e3db9162f4727b9a5e3015a`.
