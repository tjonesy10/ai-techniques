# X226: authenticated indexed source recovery

**3/3 gates.** Same X225 10,993-row signed source, transaction, reducer, receipts, outbox and 24 crash cuts. Freeze source adapter, index, reader and independent comparison before execution. 172 immutable 64-row blocks (last partial) with per-block offset/length/count/hash; trust pinned index digest, verify only accessed blocks. Every worker reads index and seeks at durable cursor; no full original source read inside indexed worker. Fresh paired baseline and indexed execution ordered base clean, indexed clean, indexed crash, base crash.

| Whole harness metric | Full clean | Indexed clean | Full crash | Indexed crash |
|---|---:|---:|---:|---:|
| Worker source bytes | 8,448,127 | 8,471,439 | 211,203,175 | 10,208,644 |
| Wall (s) | 2.863 | 2.509 | 5.093 | 3.618 |
| Child peak RSS (KiB) | 68,660 | 39,892 | 69,212 | 41,980 |
| Parent peak RSS (KiB) | 109,068 | 110,252 | 109,100 | 110,292 |
| Closed DB (B) | 16,056,320 | 16,060,416 | 16,056,320 | 16,060,416 |

All 10,433 canonical receipts, 10,881 acceptance, 8,804 planned intents, 774 state and 10,321 nonce rows and 24 exit cut observations byte-identical to X225 for both matched policies. Six deliberately corrupt index/block/cursor controls rejected by actual reader; independent complete index reconstruction byte-identical to original source. Actual traced indexed crash reads: 25 index reads/578,550 B;196 block reads/9,630,094 B; keys 13,650 B tracked separately. **95.17% fewer worker source bytes and 28.96% lower whole harness elapsed time** on the specific crash schedule. 39.3% lower child peak RSS, parent similar. Clean source bytes slightly higher by index overhead. Preparation adds 0.235s, reading 8,448,127 B and writing 8,471,439 B; each harness separately reads source once for crash selection, plus independent verification not included in worker wall. Even charging one setup and harness source read, logical source read/write traffic falls about 84% under this crash schedule (not physical disk writes); clean-only source traffic does not amortize index setup. Single matched timing pair, no claim of general speedup.

No power measurement, actual external transmission, model or real credentials. Index is trusted by pinned identity, not production trust proof. Next batch commit/acknowledgement semantics and actual durable state restore cost.

[Protocol](../../docs/vendor-indexed-source-recovery-protocol.md) · [manifest](source-manifest.json) · [audit/timing](audit.json). Registered 755beb051f5e91782433350f3f4b599a384560f7; frozen reader/audit 1f5c98be94eed61e6eff5bf1b3ad442c8af920ec; verified index digest pinned 1307a81b4d3fd22acfff852a9ecfe6a1cd45437d before candidate runs.

```sh
m=runs/X226-dev-001/source-manifest.json
prep=/tmp/x224/prepare; ref=/tmp/x216/ref; idx=/tmp/x226/index
python -m tools.x226_index "$prep/visible.json" "$m" "$idx"
python -m tools.x225_run "$prep" "$ref" "$m" /tmp/x226/base-clean clean
python -m tools.x226_run "$prep" "$ref" "$idx" "$m" /tmp/x226/index-clean clean
python -m tools.x226_run "$prep" "$ref" "$idx" "$m" /tmp/x226/index-crash crash
python -m tools.x225_run "$prep" "$ref" "$m" /tmp/x226/base-crash crash
python -m tools.x226_audit "$prep" "$idx" "$m" /tmp/x226/base-clean /tmp/x226/base-crash /tmp/x226/index-clean /tmp/x226/index-crash /tmp/x226/audit.json
```
