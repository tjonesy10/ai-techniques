# X225: integrated durable signed observations, state and planned intents

**4/4 gates.** Both X224 56-day schedules with all 10,993 input rows. One SQLite WAL/FULL transaction per input couples accepted nonce, predecessor chain, changed case state, canonical and acceptance receipts, planned intent outbox and cursor. Six cut strata × four commit stages, 24 actual process exits and 25 worker starts. Compare uninterrupted with interrupted, independent X224 author/reference census, and in-memory X224 baseline.

| Output | Expected | Clean | Interrupted |
|---|---:|---:|---:|
| Canonical receipts | 10,433 | 10,433 exact | 10,433 exact |
| Acceptance receipts | 10,881 | 10,881 exact | 10,881 exact |
| Planned intents | 8,804 | 8,804 exact | 8,804 exact |
| Accepted nonce rows | 10,321 | 10,321 exact | 10,321 exact |
| Final per-case state rows | 774 | 774 exact | 774 exact |
| Cursor | 10,993 | 10,993 | 10,993 |

All 8,705 required action decisions and 99 follow-ups preserved; 448 invalid input variants rejected, 112 replay suppressed, 13,487 daily report rows exact, and no extra actions or wrong case/revision. All 24 pre/post commit cursor observations matched registered boundary. Author policy outcomes and independent planned-intent reconstruction agree, and state snapshots match separate replay using the same reducer. All 18 corruptions (6 each durable, acceptance, and canonical policy) rejected. Real process exits, not Python exceptions; no action sent. Outbox records only **planned intent**, not an external success receipt.

| Whole worker metric | X224 in-memory | X225 clean | X225 crash |
|---|---:|---:|---:|
| Wall time (s) | 0.888 | 2.907 | 5.188 |
| Parent peak RSS (KiB) | 68,372 | 104,852 | 104,888 |
| Child peak RSS (KiB) | n/a | 62,016 | 62,560 |
| Worker source bytes | 8,448,127 | 8,448,127 | 211,203,175 |
| Harness source bytes | n/a | 8,448,127 | 8,448,127 |
| Closed DB footprint | n/a | 16,056,320 | 16,056,320 |

Parent harness reads reference/labels and selects crash cuts; RSS boundaries above are separate process maxima, not simultaneous total. Exact storage footprint after checkpoint, not physical I/O. Durability adds actual cost; 25 full source rereads are a large avoidable recovery overhead. Next indexed incremental source read plus authenticated block binding, then batching/group commit with explicit acknowledgement boundary. No model, remote calls, power measurements, real authorization or delivered action; same frozen synthetic workload, single writer.

[Protocol](../../docs/vendor-durable-integrated-policy-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [acceptance audit](auth-audit.json) · [policy audit](policy-audit.json) · [timing](timing.json). Registered 8a1cd76ed4813b17b01d02eb9f19e55647802e62; frozen eb5639eda68fd2a48623e11ea6ba4ee01ef76c36. POSIX fork, SQLite, regenerate pinned X224 prepare and X216 reference.

```sh
python -m tools.x225_run /tmp/x224/prepare /tmp/x216/ref runs/X225-dev-001/source-manifest.json /tmp/x225/clean clean
python -m tools.x225_run /tmp/x224/prepare /tmp/x216/ref runs/X225-dev-001/source-manifest.json /tmp/x225/crash crash
python -m tools.x225_audit /tmp/x216/ref /tmp/x224/prepare /tmp/x224/first /tmp/x225/clean /tmp/x225/crash /tmp/x225/audit.json
```
