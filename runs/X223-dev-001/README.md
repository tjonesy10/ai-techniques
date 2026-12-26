# X223: concurrent signed observations and commit-time freshness

**4/4 gates.** 128 paired races with 256 actual child processes; 16 reused X221 sources, four pairs each, two policies. Children synchronized using a process barrier. Prevalidated baseline checks initial parent outside transaction, keeps uniqueness and serializes writes, but omits commit-time freshness. X222 atomic policy checks current parent inside same transaction.

| Race kind | Prevalidated exact | Atomic exact |
|---|---:|---:|
| Exact signed retry | 16/16 | 16/16 |
| Distinct nonces, same parent | 0/16 | 16/16 |
| Same nonce, conflicting signed contents | 16/16 | 16/16 |
| Authorized versus wrong-role signed receipt | 16/16 | 16/16 |
| Total | 48/64 | 64/64 |

Only prevalidation with independently eligible distinct nonces failed: both acknowledged the same parent and persisted **16 extra effects** across 16 races, even though writes themselves were serialized. Atomic admits one winner and rejects stale competitor, preserves exact duplicate receipt and rejects same-nonce conflict and wrong-role receipt. Independently reconstruct both possible winners via alternate HMAC API; all 64 atomic final root/log/receipt triples and acknowledgement patterns correct. Six deliberate mutations rejected.

Whole local harness1.310s, parent peak25,644 KiB, child max20,916 KiB; no model, remote call or power measurement. Synthetic signed digest chains, not business semantic validation or distributed system guarantee. Next apply full typed source receipt protocol to the actual multi-day vendor-policy state reducer, then evaluate human-text uncertainty separately.

## Reproduce

[Protocol](../../docs/vendor-signed-event-races-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [timing](timing.json). Registered 91f882080388864839d77f3641d4d38898f23305; frozen ce549c5a846af35c4c5b7c26a0071a97f331c502. X221 fixture pins and same X222 runtime, POSIX multiprocessing fork.

```sh
python -m tools.x223_run /tmp/x221/prepare /tmp/x223/first
python -m tools.x223_audit /tmp/x221/prepare /tmp/x223/first /tmp/x223/audit.json
```
