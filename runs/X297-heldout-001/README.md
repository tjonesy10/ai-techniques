# X297: service-scoped rolling memory — completed, gate failed

The [frozen protocol](../../docs/sgd-service-stream-state.md) evaluated 384 source-disjoint dialogues, 1,079 service streams and 4,816 later observed service frames. First state, service and active intent are supplied; no actual external writes or human review. A fixed schedule provided 1,196 simulated oracle reviews, including 131 exactly correct proposed changes, 537 truly unchanged states and 528 unresolved cases. 755 multi-frame observations and 1,961 unsupported changing observations expose the narrow single-literal proposal limit.

| Policy | Correct positive entry-turns | Wrong value/absence entry-turns | Complete exact after-states |
|---|---:|---:|---:|
| Blind | 6,260 | 13,196 | 374 |
| Verified retain | 6,715 | 12,121 | 447 |
| Global invalidate | 350 | 0 | 125 |
| Schema scoped | 475 | 608 | 125 |
| Candidate scope | 3,594 | 4,258 | 126 |
| Oracle change mask (privileged) | 6,385 | 0 | 447 |

Schema scope retains 35.7% more correct positives than global, but falsely asserts 608 absences and recalls only 475/18,836 (2.52%) positives. The zero-error and 20% recall gates fail. Global invalidation avoids stale assertions at severe loss of usable memory; the unavailable oracle mask shows the value of identifying which facts actually changed. This is not ground truth for unobserved services, not evidence of real human labor or autonomous safety. Treat schema intent as a proposal, never an authority to preserve facts; need evidence for absence separately from unknown.

Shared scorer fit and all policies: 22.28 CPU seconds, 22.33 wall seconds, 318,512 KiB peak RSS. No power, paid compute or model inference API. Independent raw source join and complete ledger replay agreed on 28,896 states, all manifest counts and metrics; six corruption controls rejected. Exact repeated state and preflight receipt bytes.

See [report](report.json), [audit](audit.json), [preflight](preflight.json) and [receipt manifest](receipt-manifest.json). Reassemble complete ordered state receipt using `gzip -dc states-*.jsonl.gz > states.jsonl` and verify SHA-256 against manifest. Original source license and receipt scope: [NOTICE](NOTICE.md).

Reproduction: pinned source tree and six prior test shards are loaded from the directories specified by the frozen protocol; the local rerun used a single downloaded verified directory per source group. Run the original and independent audit, repeat and compare bytes. No raw utterances or literal values published.
