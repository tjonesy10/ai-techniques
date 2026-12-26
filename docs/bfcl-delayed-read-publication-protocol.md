# X325: Multiple workers publishing read evidence after other work changes the world

This tests an agent-human board failure mode: one worker observes a fact, other workers continue interacting, and the first worker later tries to report its old result as current. X324 tested synthetic state changes; X325 instead uses the subsequent **actual public source trajectory** states, preserving the original action and scope. No model-generated prior state, no actual agent or human messages, no external actions.

Replay the same 50 pinned public BFCL filesystem-involving oracle prefixes with exact tree/map cross-check. For every retained read call, create delayed publication when 1, 2 or 3 more retained source calls have finished within that same dialogue. Preflight counted 121 structurally eligible delays using X319 operation-name receipts, not validity outcomes. Do not drop delays by later state or score. The original observation is always preserved as a historical receipt; decide only whether it can additionally be published as current. Scope identity (root/cwd) and exact returned value must still match, evaluated by reconstructing the later state in original source tree and independently flat map. Policy:
- Blind always publish original result as current.
- Strict event revision holds after any intervening source event.
- Full-state digest holds whenever complete observable mock state has changed.
- Unchanged X324 scoped dependency projection checks operation-relevant state and scope.

Report correct current publication, stale current publication, historical-safe (unnecessary refresh/hold), correctly historical-stale for all four. Gate: all 121 delays; blind >=20 stale; scoped zero stale, >=10 extra safe current vs full-state baseline, at least half baseline needless holds recovered, scoped CPU <=2x full-state check CPU. Cost measurement includes before/after hash checks only, not source replay or verification, and on tiny states may be noisy. Do not treat as safety guarantee for actual external APIs, concurrent mutations during check/release, or user goal changes. An actual board would require atomic validation with publication and a separate authority check. Event revision is deliberately strict baseline; no-op or read-only events count.

Repeat from pinned data, independently compare return values in tree and flat implementations, exact hashed receipt rows and aggregate counters. Use independent membership tally and copied corrupted publication flag rejection. No raw user content or state archived, no real publication, no paid compute or power.

```sh
python -m tools.x325_bfcl_async_read_publication --source /tmp/bfcl-multi --output /tmp/x325
python -m tools.x325_bfcl_async_read_publication --source /tmp/bfcl-multi --output /tmp/x325 --audit
```
