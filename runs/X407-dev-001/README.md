# X407 — actual provider lock contention and abrupt process exits

[Registered protocol](../../docs/provider-lock-crash.md); initial freeze `47d003aad58b7a491b7f49a2ec7513bbf0ce6131`. Initial fixture failed after 198 complete histories when holder commit got SQLITE_BUSY; [partial histories](first-attempt-partial.jsonl) and [failure description](first-attempt-failure.txt) are retained. Bounded three-second holder/third worker busy timeout repaired at `6805d0bc020c2622c455dc3fd17758edf0ac830e` before full rerun. No acceptance criteria changed.

All seven frozen gates pass on the repaired run. Every independent contender actually attempted acquisition while the holder transaction remained live and returned SQLite error code 5. In each arm, 72 holders exited before commit, 72 after durable commit before acknowledgement, and 72 completed normally. Independent audit reconciles tentative holder state, exact exit codes, subsequent acknowledgements, and reopened provider state.

| Policy | Cases | Observed contention | Before/after commit exits | Excess effects | Unauthorized effects |
|---|---:|---:|---:|---:|---:|
| Atomic current grant, cached receipt | 216 | 216 | 72/72 | 24 | 0 |
| Atomic receipt, grant, and generation fence | 216 | 216 | 72/72 | 0 | 0 |

Fenced arm retained all four historical predecessor writes whose acknowledgements were lost in the holder exit. The three intentional corrupted traces were rejected. Authorization and receipt ordering inside an atomic provider operation matters, not merely checking the current grant. The initial failure also shows that conflict-aware timeout and error handling are distinct from logical safety.

Local SQLite rollback-journal fixture, one action, one predecessor and one recovery. Actual lock conflict and process termination, not arbitrary order of blocking acquisition, remote service or power-loss proof. The abstract Lean proof from X406 is not a proof of SQLite, and this is development evidence. No latency or energy claim.

Reproduce: `timeout 120s python tools/x407_lock_fixture.py /tmp/x407.jsonl`; `timeout 30s python tools/x407_lock_audit.py /tmp/x407.jsonl`. [Metrics](metrics.json), [full receipts](receipts.jsonl). Next: independently competing recovery workers across multiple action scopes/keys, with duplicate retries, authority assignment and durable receipt reconciliation.
