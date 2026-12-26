# X326: Durable publication and revalidated views for a shared agent board

X325 established that the X324 operation-scoped cert correctly classified 121 delayed source observations. Now test the storage and publication contract that an actual collaborative agent board would need: verify freshness atomically at publish, preserve the original observed revision, prevent duplicate publication under interrupted transactions, and never represent a once-current receipt as permanently current. This is an isolated temporary SQLite **mock** board, not user messages, actual external services, or user-authorized actions.

Use all 121 X325 delay cases from the unchanged verified source prefixes and frozen scoped signature. Preflight from X319 receipt metadata also identified 73 cases with one more retained source event after publication. Keep every such case. For each:
1. Store one source read observation with typed action, scope signature, result hash, observed revision. Read a cached eligibility decision while world state is the original state.
2. A separate world update transaction moves head to the later actual source state before publication; cached decision would always say current even when stale. This is deterministic stale-check interleaving, comparison is a simulated bad decision, not a second real board.
3. Publication transaction acquires SQLite write lock, rechecks the current head and scoped signature and stores immutable observation identity, publication revision, and current-at-publication status. Alternative pre- and post-commit actual child process exits, then retry same board event ID. Read back record, compare exact reference return + scope identity, and retry again: one board row and one source observation, original receipt preserved.
4. Where another source event exists, update head again and query a consistent read transaction that calculates **currently valid** from the unchanged observation cert and latest head. Preserve current-at-publication separately. Compare a static current-at-publication label to true later validity, including newly stale and newly safe. No actual external publish.

Primary gates: all121 delayed cases, all73 later views, >=50 actual process exits per crash window, >=20 cached stale decisions exposed, all121 atomic decisions match exact independent output/scope, all121 exact-once board rows and duplicate receipts, >=1 newly stale static label, all73 live views match exact independent result/scope. All eight required. Real DB uses synchronous FULL; transaction boundary is local, with both writers sharing the same DB. Test deterministic competing update before publish; not a proof against arbitrary concurrency or external side effects. Source-authorized oracle calls only; no user intent, authority or official leaderboard guarantees. Hashes unkeyed, not adversarial signature security. Report complete process wall + parent/child CPU and file bytes, no power.

Repeat entire fresh DB campaign with identical receipt rows/decision counters, resource times may vary. Compare actual source tree versus flat read output and scope at both revisions. Synthetic single-case crash/revalidation passed before registration. No evaluation state through actual board before freeze.

```sh
python -m tools.x326_transactional_read_board --source /tmp/bfcl-multi --output /tmp/x326
python -m tools.x326_transactional_read_board --source /tmp/bfcl-multi --output /tmp/x326-audit
```
