# X245: durable scope authority across revisions

**6/6 gates passed.** A verified candidate can go stale before publication. Recheck the exact active scope digest in the same transaction as publication and its receipt. This preserved 140 correct publications with no stale releases or unnecessary holds. Cached prior approval produced 194 stale releases; requiring unchanged global root generation instead preserved only 78 valid publications and unnecessarily held 62 unaffected scopes.

31 real-source verified packages from X243/X244 are reused; all subsequent authority/source revisions are synthetic. 31×10 normal scenarios×3 policies = 930, plus first 8 requests×3 actual process-exit scenarios×3 policies = 72. 1,002 independent local SQLite cases; exact source scope/authority changes, not actual financial filings or external effects. All modes use the same atomic stable-idempotency publication/receipt tables; only authority gate differs.

| Policy | Correct publications | Stale publications | Holds | Unnecessary holds | Historical retries | Duplicate effects |
|---|---:|---:|---:|---:|---:|---:|
| Cached earlier verification | 140 | 194 | 0 | 0 | 39 | 0 |
| Strict global generation | 78 | 0 | 256 | 62 | 39 | 0 |
| Atomic current scope | 140 | 0 | 194 | 0 | 39 | 0 |

Each policy rejected 31 stale-generation authority updates. Each survived 24 real child-process exits: pre-commit exit, pre-commit exit with authority revision before retry, and post-commit exit with revision before retry. All historical retries returned HISTORICAL instead of creating another effect or asserting that the old publication remains currently valid. The source-level synthetic correction, same-number new snapshot, missing role, conflicting values and revocation all invalidate the previous leaf. An unrelated root change leaves the unchanged leaf usable. A separate SQLite connection commits an actual authorization change between preflight and publication; exact schedule, not uncontrolled concurrency.

Independent oracle rebuilt expected leaf states/digests, root transitions, CAS decisions and exact receipt/effect records, inspected all 1,002 separate SQLite databases with integrity checks and independently rejected six corrupted audit records. Second full execution was byte-identical at canonical receipt level. No human or live endpoint action. [Aggregate results](summary.json), [protocol](../../docs/sec-scope-authority-transition-protocol.md).

Total candidate wall 2.304 s; parent CPU 2.163 s plus exited-child CPU 0.140 s, peak process RSS 44,336 KiB (parent, not peak across all children); 49,250,304 bytes in 1,002 independent DB files. Per-policy wall 0.740/0.727/0.717 s. No general latency superiority inferred, no source download, independent audit/repeat or energy included.

**Boundary:** The authority borrows an independently verified initial projection and explicit synthetic replacement state. It does not establish truth of a revised source or authenticate its publisher. The transaction is local; for a remote action the endpoint must support equivalent current-scope authority, idempotency and receipt reconciliation (see [X228](../X228-dev-001/README.md)). New revisions with valid changed facts need independently reattested current candidates; this experiment tests rejection of old candidates and retention of historical releases, not autonomous correction. Next test checked reattestation and publication on changed but valid scopes vs explicit unknown/conflict/revocation and historical receipt preservation.
