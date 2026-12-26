# X224: integrated authenticated observations through 56-day policy

**3/3 gates.** Reuse both X216 56-day source tapes with an explicit synthetic signed structured source contract. The source adapter uses author-typed events only, without reference actions, expected reports or policy labels. The unchanged X215 independent Case reducer consumes verified events and exact attachments; cutoffs use the existing scheduler.

All 10,433 canonical receipts are byte-identical to X216 sequential text baseline and independently match author reference: 10,321 observations (8,705 decisions; 1,616 silence), 99 proactive follow-ups, 13,487 complete report rows, 1,744 attachment receipts; zero extra action or wrong case/revision. All 448 injected invalids (wrong role, stale predecessor, signed mention, modified display) rejected, 112 exact replays suppressed before policy. 10,881 acceptance receipts checked with six deliberate receipt corruptions rejected, six independent canonical policy corruptions rejected, both exact repeats. No external action.

This is a **structured input contract**, not natural-language understanding or real source authentication. Synthetic HMAC keys and per-case accepted predecessor chain, reused source, sequential state only; X222/X223 durability and concurrency tested separately on smaller synthetic chains. No power measurement. CPU timing and source bytes in [timing](timing.json). Next combine actual durable acceptance, reducer and outbox receipts, then independently test more realistic human language.

[Protocol](../../docs/vendor-authenticated-policy-integration-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [policy audit](policy-audit.json). Registered fe3bdb8968ed9eb65c978f5fdebbf61ab5d06c2c; frozen 99136a057227868e5f94f589d74b1e98f35bcb1e. Regenerate X218/X220/X221 source selections, pinned X216 reference.

```sh
python -m tools.x224_prepare /tmp/x216/ref /tmp/x218/prepare/selection.json /tmp/x220/prepare/selection.json /tmp/x221/prepare/selection.json runs/X224-dev-001/source-manifest.json /tmp/x224/prepare
python -m tools.x224_run /tmp/x224/prepare /tmp/x224/first
python -m tools.x224_run /tmp/x224/prepare /tmp/x224/repeat
python -m tools.x224_audit /tmp/x216/ref /tmp/x224/prepare /tmp/x216/sequential /tmp/x224/first /tmp/x224/repeat /tmp/x224/audit.json
```
