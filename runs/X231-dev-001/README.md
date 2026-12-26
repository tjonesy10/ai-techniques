# X231: lossless delta receipts and random-access anchors

**4/4 gates.** Reuse X230's exact source projection and independently audited 584 full snapshots. Four policies (delta-only and every-16 full anchors, each clean and interrupted by 24 actual exits). All 2,336 boundary reconstructions and random access queries match full baseline; actual durable source pointer, contacts, cursor, head, receipt and anchor tables independently checked. Eight controls rejected: deleted/reordered delta, corrupted source digest, prior digest, rehashed wrong summary, changed/missing anchor, altered receipt ordinal (not a separate injected persistent-DB cursor corruption; real DB cursor checked). No semantic reply inference.

| Policy | Receipt + anchor bytes | Closed DB | Clean / crash wall | Logical random access bytes (all queries) | Worst delta replay |
|---|---:|---:|---:|---:|---:|
| Full X230 | 1,819,404 | 2,416,640 | .106/.225 s | 1,819,404 | 0 |
| Delta-only | 293,451 | 569,344 | .046/.198 s | 6,556,336 | 84 |
| Delta + anchor every 16 | 407,495 | 712,704 | .050/.170 s | 3,532,299 | 15 |

Delta-only saves 83.87% serialized receipt history and 76.44% closed DB relative to full, every-16 anchors save 77.60% and 70.51%. Anchor cap cuts worst replay 84→15 and reduces total random-access logical bytes by 46.12% versus no anchors; still 1.94× full snapshots for one query per boundary. Use compact deltas when writes dominate; choose checkpoint interval from actual read workload. Anchors validated against independently sourced full history before random access, so reported read cost does not include first-time anchor trust establishment. Source/index read bytes unchanged; full export size includes all repeated snapshots and compact export includes all anchors. CPU timing single pairs, no statistically established speedup. Chain hashes bind source and sequence relative to verified source, not cryptographic issuer authentication. Same-source development result; no model inference, real contact or power.

[Protocol](../../docs/cooperation-delta-receipt-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json). Registered a225f85c4d43ba6e0649c104cb1037254fc960fb; frozen ce53789b3a22b5405a54dfb8286272a3ca43535b. Recreate X230 indexed projection and clean baseline.

```sh
d=/tmp/x231; mkdir -p "$d"; m=runs/X231-dev-001/source-manifest.json
for k in 0 16; do for mode in clean crash; do python -m tools.x231_run /tmp/x230/index "$m" "$d/$mode-$k" "$mode" "$k"; done; done
python -m tools.x231_audit /tmp/x230/proj/visible.json /tmp/x230/clean "$d" "$m" "$d/audit.json"
```
