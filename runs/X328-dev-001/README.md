# X328: Actor-scoped transactional board

[Frozen protocol](../../docs/tau-retail-actor-board-protocol.md). 1,224 local mock board transactions across the same 153 public synthetic retail source positions as X327, eight controlled state variants each, with four sequential views per transaction. Current authorization binds the original receipt audience to the current actor, order owner, and reciprocal membership. A later owner may access their current order under the mock policy but **not another actor's earlier private evidence receipt**. Freshness and disclosure are distinct.

| Policy | Exact class / 4,896 | False disclosures | Needless holds | False current labels |
|---|---:|---:|---:|---:|
| cached_original | 1618 | 1937 | 0 | 1341 |
| full_snapshot | 2214 | 0 | 2682 | 0 |
| static_publish | 2512 | 447 | 1490 | 298 |
| scoped_live | 4896 | 0 | 0 | 0 |

All 11 gates passed. A current-account board classifies all 2,065 hidden, 1,490 current, and 1,341 historical views without returning any receipt for a hidden view. The 1,224 primary forced exits (612 before, 612 after commit) recovered the exact event, rejected conflicting retries, and retained exactly one archive and board row per case. A second fresh campaign repeated every receipt exactly, including 1,224 additional actual exits; independent direct labels and recount cover 19,584 policy decisions. The deliberately corrupted copy was rejected after the separate audit replay (1,224 more exits, elapsed/CPU not logged due to intentional rejection).

Primary parent+child CPU 6.970s, wall 6.845s; second campaign CPU 6.699s. Cumulative isolated DB storage 35,094,528 bytes, not one persistent production database. Archive retention is not visibility, and positive replay results do not establish real authentication, permission enforcement under arbitrary concurrency, or autonomous multi-agent capability. No actual external account data, tools, model inference, messages, paid compute, or power.

[Report](report.json) · [Audit](audit.json) · [Compressed, hashed-only receipts](rows.jsonl.gz.b64). Rehydrate with:

```sh
base64 -d runs/X328-dev-001/rows.jsonl.gz.b64 | gzip -d > /tmp/x328/rows.jsonl
```

The decompressed receipt SHA256 is `b93e5432bbb59580f8af9c18ebebeea327bb76ee0ba2ff06d9fa3bb4b262fc15`. The compressed representation is lossless; source replay regenerates all rows.
