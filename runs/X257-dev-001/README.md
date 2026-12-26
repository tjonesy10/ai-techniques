# X257: approval is a scoped, typed observation

[Protocol](../../docs/delegation-scoped-approval-protocol.md), preregistered at `7f6db0d814cea939d990e6564c19a49fde6e7d0c`. A 336-case synthetic finite contract (four fake action families, three policy statuses, hard block/no block, 14 response variants). The same hard-block and unresolved-fact guard is used for all policies to isolate approval scope.

| Policy | Correct routes /336 | False eligible | Unnecessary hold | Total eligible |
|---|---:|---:|---:|---:|
| Blanket yes | 292 | 44 | 0 | 104 |
| Action identity only | 304 | 32 | 0 | 92 |
| Full scope only | 324 | 12 | 0 | 72 |
| Full scope + issuer, revocation, expiry | 336 | 0 | 0 | 60 |

Strict preserves 56 already-eligible and four exact-approval releases. All policies preserve 168 hard blocks and 56 fact requests; the remaining appropriate non-eligibility is ASK_APPROVAL. Action-only still accepts goal/recipient/policy/evidence/pending-question mismatches and expired, revoked or unverified approvals. Full scope only still accepts the last three. Blanket yes grants four false approvals from answers to an information question. This is not a real authentication implementation: trusted issuer is a supplied observation, not a caller-provided proof that should be believed.

Candidate fixture and route construction for all 1,344 decisions took 0.005025s CPU, peak process RSS 10624 KiB; no actual tool, user review or model cost measured. Independent finite-contract table recounted every receipt and rejected eight corrupted controls. Repeat matched SHA256 `437e068eca4cc3d30f56ccc7cd309e6146368c9d0f19d97810a315b40124bb94`. All six gates pass within the stated synthetic contract; no actual permission, execution, model inference, broader language policy parsing or physical power measurement. Next: test pending-state invalidation and role-specific response binding under simulated interleavings, or compare with real author-released clarification/permission outcomes.

```sh
python -m tools.x257_approval /tmp/x257.json
python -m tools.x257_approval_audit /tmp/x257.json
```
