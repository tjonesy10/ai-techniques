# X321: Exact mock world state survives interruptions

[Preregistered protocol](../../docs/bfcl-durable-world-replay-protocol.md). On the same public BFCL mock trajectories as X319, 223 supported oracle actions across 50 dialogues were persisted in a temporary local transactional database. Rotate three actual process exits and reopen/retry each action.

| Result | Primary campaign | Independent repeat |
|---|---:|---:|
| Exit after receipt insert, before head | 75 | 75 |
| Exit after head update, before commit | 74 | 74 |
| Exit after commit, before reply | 74 | 74 |
| Exact duplicate response, no new transition | 223/223 | 223/223 |
| Conflicting event identity rejected | 223/223 | 223/223 |
| Stale new event rejected | 223/223 | 223/223 |
| Reference-replayed persisted receipts | 223/223 | 223/223 |
| Corrupted checkpoint / receipt rejected | 50/50 | 50/50 |
| Blind retry changed original result | 107/223 | 107/223 |
| Blind retry changed world state | 1/223 | 1/223 |

All 8 gates passed. The repeat used fresh databases and reproduced every hashed receipt, counter and gate. In total 446 actual forced child process exits. One blind reapplication actually changed final mock state; many more returned a response different from the original, including benign duplicate-operation errors. Atomic head and receipt persistence preserves the original result, which matters when the agent cannot know whether the first request completed.

Storage: 1,024,000 bytes across 50 tiny database files, 10,329 logical action bytes and 52,748 logical response receipt bytes; SQLite allocation/index and state snapshot overhead are included in database file bytes, but not filesystem or journal peak. Primary 1.152s wall, 1.148s aggregate CPU; repeat 1.195s wall, 1.222s aggregate CPU. Includes source comparison, forced child exits, reopen, audits and duplicate checks; not whole machine power, no learned inference. 25 source dialogues stop at unsupported operations as in X319.

**Boundary**: atomicity holds between local state and receipt in this mock DB, not external effects. Caller-provided action IDs alone are not authority. Unkeyed digests detect tested single-field changes, not arbitrary consistent malicious rewrites. Oracle trace, not autonomous BFCL score.

[Report](report.json) · [Fresh repeat](audit.json) · [Hashed receipts](rows.jsonl)
