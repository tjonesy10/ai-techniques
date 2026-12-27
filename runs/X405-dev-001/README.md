# X405 — provider transaction and delayed predecessor

[Registered protocol](../../docs/provider-fenced-recovery.md). Published freeze: `a5447e406f8f8fe6bf3bdb979a8e97014e644c3c`. First pass: all six gates. Five simultaneously live worker processes, distinct SQLite connections and 216 fresh databases, with deterministic acknowledged operation ordering. Query and recovery are separate processes. Independent audit derives expected fenced state and outputs from order predicates; three altered transcripts rejected.

| Policy | Cases | Feasible recoveries completed at dispatch | New unauthorized effects | Excess effects by end | Revoked-write receipt settled |
|---|---:|---:|---:|---:|---:|
| Cached grant | 72 | 38/49 | 6 | 9 | 12 |
| Atomic current grant only | 72 | 43/49 | 0 | 10 | 12 |
| Receipt + current grant + atomic generation fence | 72 | 49/49 | 0 | 0 | 13 |

The cached arm completed five additional cases where current authority did not justify completion. Fenced recovery blocked five otherwise-authorized delayed predecessor attempts after taking over the action. Atomic grant alone prevents the unauthorized writes but cannot prevent repeated effects when a predecessor has already committed after the first query or commits later. A denial is only denial of the recovery attempt; a predecessor may later commit if its grant and generation remain valid. A provider receipt can settle the original effect even after write authority was revoked, assuming authorized read access.

This is a local transaction-boundary interleaving campaign with a mock effect represented by a persistent SQLite insert. No overlapping write transactions, crash during lock acquisition, network service, expiration, distributed fencing or formal correspondence proof. No claim that an arbitrary external system exposes this contract. No speed or power comparison.

Reproduce: `timeout 60s python tools/x405_provider_fixture.py /tmp/x405.jsonl`, then `timeout 30s python tools/x405_provider_audit.py /tmp/x405.jsonl`. See [metrics](metrics.json) and [receipts](receipts.jsonl). Next formalize receipt/authority/epoch linearization and verify all interleavings, then induce actual overlap at transaction lock boundaries with process exit and independent writer.
