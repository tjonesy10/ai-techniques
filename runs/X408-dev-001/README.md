# X408 — scope and payload bound reconciliation
Protocol: [frozen design](../../docs/scoped-payload-lock.md). All 288 independent local database histories produced actual SQLITE_BUSY contention; 192 abrupt child exits. Independent audit passed 8/8 gates and rejected all four altered traces.

| Policy | Foreign receipt settlements | Payload mismatch settlements | Missed independent effects | Conflicts rejected | Correct lost-ack reconciliations |
|---|---:|---:|---:|---:|---:|
| Key only | 8 | 8 | 4 | 0 | 4 |
| Scope + key | 0 | 8 | 0 | 0 | 4 |
| Scope + key + exact payload | 0 | 0 | 0 | 8 | 4 |

All arms had zero duplicate durable rows and zero unauthorized fresh effects; the composite unique constraint and grant check were common. Key-only lookup nonetheless incorrectly settled eight foreign-scope requests and missed four independent permitted effects. Scope binding alone did not prevent mismatched payload acknowledgements. Bound reconciliation retained all valid identical retries. This is a controlled local SQLite mock, static grants with no read authorization model, actual keyed payload strings rather than authenticated canonical digests; does not prove external service behavior, privacy or arbitrary interleavings.

Reproduce: `timeout 120s python tools/x408_scoped_fixture.py /tmp/x408.jsonl` then `timeout 30s python tools/x408_scoped_audit.py /tmp/x408.jsonl`.
