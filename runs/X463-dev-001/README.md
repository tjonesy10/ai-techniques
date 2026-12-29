# X463: Revision-aware repair of compiled specialists

[Protocol](../../docs/wsp-revision-protocol.md) · [Score](score.json) · [Independent audit](audit.json) · [Preregistration](preregistration.json).

56 fresh strict four-state teachers, initial exact active identification, then 18 output changes, 18 transition changes, 12 revision-only cases with identical behavior, and eight outside-family replacements with an externally revoked bound. Synthetic authoritative current receipts; no language model. A receipt's scope, revision and value digest must match the current manifest before reuse.

| In-family arm | Correct candidate | Wrong candidate | Holds | Fresh reads | Symbols |
|---|---:|---:|---:|---:|---:|
| Stale compiled program | 12 | 36 | 0 | 0 | 0 |
| Blind old evidence | 12 | 36 | 0 | 0 | 0 |
| Cold re-identification | 48 | 0 | 0 | 794 | 3,144 |
| Revision-guarded reuse | 48 | 0 | 0 | 267 | 974 |

Guarded reuse reduces fresh reads 66.4%, input symbols 69.0% and selection/filtering CPU about 88.7% (0.0893 vs 0.7907 s). It retains 525 old receipts, and reconstructs all 48 exact programs including 36 mechanism changes. In unchanged-behavior cases, 21 fresh reads instead of 194; the old certificate still cannot authorize a current release. Manifest construction and independent receipt validation are included in total primary CPU, not these selection-only timings. Costs of obtaining an authoritative manifest or checking real source truth are not measured.

All eight outside-family replacements produce wrong bounded singletons even with correct current receipts. The explicit revocation holds every one; the system has NOT discovered the invalid bound on its own. If the bound were falsely asserted, the admission gate would not save it. This is a key unresolved issue and an opportunity for external model-adequacy tests.

All 56 stale certificates, 56 altered artifact checks and 1,214 stale/forged source receipt controls blocked, eight revoked cases held. All 384 released float32 recurrent traces match teacher output prefixes on longer 8/12/16/24-token words. Independent auditor reconstructed all 224 histories, tensor artifact digests and all released output prefixes; two corruptions rejected; byte-identical repeat. All six frozen gates pass.

Primary CPU 3.942 s (bank 0.924, initial identification 0.879, compilation/rollout 0.280); peak 72,916 KiB; independent audit 5.186 CPU s. This is a prototype conditional on trusted fixture authority, not a cryptographically secure distributed runtime. No general learning or power claim. Next: move from exact synthetic receipts to independently checked text proposals and explicit mechanism assumptions; evaluate bound misspecification separately.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.x463_wsp_revision /tmp/x463
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.audit_x463_wsp_revision /tmp/x463
cmp /tmp/x463/receipts.json.gz runs/X463-dev-001/receipts.json.gz
python3 -m unittest discover -s tests -p test_wsp_revision.py
```
