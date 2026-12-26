# X221: signed typed observations and scoped authority

**4/4 gates.** 112 X216 source positions (16 per seven email types, disjoint from X218/X220), 10 isolated synthetic receipt cases each, 1,120 receipts and 4,480 policy outcomes. Two valid cases per source (signed canonical and signed framed current assertion) plus eight invalid cases (forgery, wrong-role valid MAC, stale state, consumed nonce, signed mention, altered display, altered event, signed wrong case). The display text is presentation only: an authenticated *structured* assertion is the observation, not a claim read from prose.

| Policy | Valid accepted (224) | Invalid accepted (896) |
|---|---:|---:|
| Strict visible-text parser | 112 | 784 |
| Typed fields without authentication | 224 | 896 |
| MAC and display-body binding only | 224 | 560 |
| Scoped typed event verification | 224 | 0 |

The MAC-only policy rejects unsigned modifications and forged tags, but accepts all signed wrong-role, stale, replayed, mention-only and wrong-case envelopes. Complete gate confirms the MAC, body hash, current state digest and policy epoch, authorized issuer for event type, scope, case/family, unused nonce. Exactly 224 valid typed observations, all 896 invalid rejected; paired disjoint fixture and independent HMAC API/typed reference, six deliberate receipt corruptions rejected, exact repeat.

Combined deterministic worker wall0.0604/0.0457s, peak16,108/16,104 KiB, input1,171,849 B and receipt653,482 B. No model, remote call or energy measurement. This is a synthetic origin/authority protocol test with known keys and supplied current state context; not cryptographic security proof, durable nonce handling, actual trust distribution, signature key compromise, or factual truth of an authorized source. No real email or business action. A verified observation is not permission to execute an action. Next integrate actual consumed-nonce persistence and atomic state transition/recovery under duplicate/concurrent receipts.

## Reproduce

[Protocol](../../docs/vendor-typed-event-authority-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [timing](timing.json). Registered e4e09402568c24637449d4df7891da57d6d312c4; frozen 654aa96ac60be51a70bc806e1f61b8dd5727022d. Synthetic keys generated from explicit fixture strings, no secrets.

```sh
python -m tools.x221_prepare /tmp/x216/ref /tmp/x218/prepare/selection.json /tmp/x220/prepare/selection.json runs/X221-dev-001/source-manifest.json /tmp/x221/prepare
python -m tools.x221_run /tmp/x221/prepare /tmp/x221/first
python -m tools.x221_run /tmp/x221/prepare /tmp/x221/repeat
python -m tools.x221_audit /tmp/x221/prepare /tmp/x221/first /tmp/x221/repeat /tmp/x221/audit.json
```
