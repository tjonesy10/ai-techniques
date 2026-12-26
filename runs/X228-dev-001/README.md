# X228: execution evidence and commit-time authority

**4/4 gates.** A planned intent is not proof of an executed effect. Select 16 X225 intents per seven types, each with a later author-reference epoch. Compare blind new-key retries, stable-key verified readback with client preflight, and the same with service-side commit-time epoch validation. Nine scenarios per intent: normal, timeout before effect, timeout after effect, actual child loss after response, corrupted response, corrupted response and query, permanent rejection, stale before preflight, and stale at service commit. The last scenario models different preflight and service epochs; it is not an actual timed concurrent update.

| Policy | Exact outcomes / 1,008 | Stale effects | Duplicate effects | False completion | Complete | Hold | Rejected | Actual effects |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Blind retry | 336 | 224 | 224 | 448 | 896 | 0 | 112 | 1,120 |
| Stable + preflight | 896 | 112 | 0 | 0 | 560 | 224 | 224 | 784 |
| Stable + service authority | 1,008 | 0 | 0 | 0 | 560 | 112 | 336 | 672 |

Complete policy correctly holds 112 real mock effects where evidence cannot be authenticated: do not claim completion and do not blindly retry. Independent auditor checks complete receipt bindings, signatures, service DB rows, and exact outcome. 336 actual process exits and six corrupted controls. Policy wall times 1.026/1.049/1.001 seconds; not a speed advantage claim. Service uses synthetic fixture keys and local SQLite only. The service must support stable idempotency, authoritative current epoch and authenticated readback; many external APIs do not. The exact epoch criterion is conservative. No messages sent, no real credentials or power measurements.

[Protocol](../../docs/vendor-mock-effect-receipt-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json). Registered 16a31d0c7544520e0ea68e51e39c1f09a62e2ac0; frozen 418984467d7a3b3838ad515a06545c2aa506b663.

```sh
python -m tools.x228_prepare /tmp/x216/ref /tmp/x225/clean/outbox.json runs/X228-dev-001/source-manifest.json /tmp/x228/prepare
for p in blind preflight complete; do python -m tools.x228_run /tmp/x228/prepare /tmp/x228/$p $p; done
python -m tools.x228_audit /tmp/x228/prepare /tmp/x228/{blind,preflight,complete} /tmp/x228/audit.json
```
