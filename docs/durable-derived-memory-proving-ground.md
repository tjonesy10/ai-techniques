# X65 durable derived memory

X64 showed that predicate footprints need to include rows newly qualifying for a view. X65 tests that source state and derived-cache invalidation remain consistent if a worker exits at a transactional boundary. Use two fresh generated X64 fixture seeds 6501 (one change/batch) and 6502 (eight), first 24 batches, 24 queried views per batch. No external effects.

Three SQLite policies, all with stable digest-bound event key and query key:
- atomic-global: source mutations, event receipt, incremented source revision and invalidate all cached views in one transaction;
- split: deliberately unsafe baseline commits source/event receipt before scoped invalidation, then commits invalidation separately; replay recognizes event and skips invalidation;
- atomic-scoped: source, event ledger and predicate contribution-based invalidation in one transaction.

Reject event key collision, before-image mismatch, incorrect expected source revision; same exact event returns original revision. Query receipt is bound to view and expected revision; replay of past receipt is explicitly historical, not fresh. Fresh request at wrong revision is rejected. Cache lookup/recompute and receipt commit atomically. Trusted fixed views; no adversarial DB edits.

Actual worker exits via os._exit at batches 3,7,11,15,19,23: pre, mid, post, repeated twice. Pre after row writes before event receipt; mid after source/event statements (committed only in split); post after transaction completion. Query postcommit exit at batches 5 and 17 on first requested view, then retry. Every batch after first replay previous first query key to test historical classification. Deliberate conflicting event/query keys and stale revision probes. Independently replay fixture on in-memory SQLite, verify exact query hashes, revision and receipt identity, cached hit vs miss and scan counts, ledger counts, eight corruption controls. Record process status, cost including local process startup/retry and database sizes, no measured energy or remote provider. Results local development, no proof of external exactly-once or malicious-worker security.
