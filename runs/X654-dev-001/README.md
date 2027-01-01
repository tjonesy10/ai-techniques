# X654: minimal trusted snapshot lookup

[Protocol](../../docs/minimal-trusted-lookup.md) | [Actual Rust CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53210069100) | [Materialized timing and controls](compiled-comparison.json)

All preregistered checks passed. Six exact immutable public SPDX snapshot
queries matched SQLite JSON projection; 36 invalid controls held.
Both wrapper signatures reject caller-supplied pins. Eighteen durable
groups produced complete source-bound receipts and three exact replays
each; all 18 revoked-read and 18 changed-source later replays held.
All 592 prior integration rows and 240 graph replay rows match their
committed artifacts exactly, and 1,152 Rust policy rows pass.

| Round | Direct/cold durable CPU | Direct/three durable replays CPU |
| --- | ---: | ---: |
| 0 | 6.22% | 45.95% |
| 1 | 6.41% | 47.01% |
| 2 | 6.33% | 47.71% |

All three rounds clear the 10% improvement gate, even on repeat reads.
Full cold comparison includes provisioning and first publication; repeat
comparison includes only three replays, with child CPU counted. Each
arm starts from the same already-loaded source bytes; no network time,
model inference or energy measurement. Per-group timing is retained,
not a hardware-independent latency claim.

Recommendation: use direct exact snapshot read for immutable public
reference questions where no durable effect or live authorization fence
is required. Keep the durable runtime for actions, revision-sensitive
publication and crash/revocation reconciliation. The direct result is
not an effect receipt; the workload has deliberately weaker requirements.
The module-owned historical pin excludes accidental request-level
override, not arbitrary in-process tampering or publisher compromise.
The direct function assumes immutable bytes and a trusted snapshot grant.
The prior low-level fixture remains available to adversarial test code,
not a protected production interface.

Next: combine this narrow read path with a genuinely measured text
proposer and independent typed acceptance in W1/W2. Do not introduce
workflow machinery into pure exact reads without a named requirement.
