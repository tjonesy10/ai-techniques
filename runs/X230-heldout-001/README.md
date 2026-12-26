# X230: durable communication memory on released agent transcripts

**4/4 gates.** New source and domain: [Cooperation Bench](https://arxiv.org/html/2612.15271v1), [CC BY 4.0 publisher dataset](https://huggingface.co/datasets/ScaleAI/cooperation-bench/tree/63b7a0ae359942b23df7a481ddcaa8a9f2db3133). 16 actual historical model transcripts across eight fictional property-management tasks, first lexicographic Fable and Astra trace per registered task. One disjoint development trace inspected for schema; no heldout grades used. Exact source digests pinned before execution. Indexed per-counterparty state and ordered immutable pointer history, with atomic cursor and checkpoint receipt. All 584 boundary snapshots exact against direct independent raw prefix census; clean/crash actual DB rows and receipts exact after 24 actual process exits, six negative controls.

| Metric | Result |
|---|---:|
| Publisher send / inbound msg markers | 433 / 151 |
| Unknown counterpart markers | 145 |
| Full history exact (latest-only) | 70/584 |
| Latest direction exact (latest-only) | 584/584 |
| Full history exact (indexed) | 584/584 |
| Raw prefix row visits | 103,218 |
| One-pass projected input rows | 584 |
| Clean / crash indexed source bytes | 127,063 / 491,760 |
| Clean / crash whole harness wall | .106 / .225 s |
| Closed DB each | 2,416,640 bytes |
| Exported full snapshot history each | 1,819,404 bytes |

Projection takes .068 seconds, index .007 seconds, source projection 125,628 bytes; raw prefix analysis .373s includes independent validation and controls. Row visits measure raw-prefix scan work versus projected input rows; indexed snapshot generation still enumerates existing pointer history. Do not interpret ratio as total compute or I/O speedup. Storing repeated full snapshots increases footprint; next replace repetitions by independently verifiable delta receipts.

**Limits:** the publisher labels some non-message tool writes as send, and many have empty counterpart. These are exact retrospective source markers, not proof of questions, replies, authority, notification, agent-visible facts, actual deliveries, or official task success. Latest direction is not semantic open obligation. Authors report strict all-three-run success no higher than 38.7% on the 75-task suite; this study does not score the task outcomes. No raw transcript text, real contact, paid inference or power measurement.

[Protocol](../../docs/cooperation-trace-recovery-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json). Registered 8bb9934b5e129e915b7f03a60de42be166c0973f, frozen 9b9e580fe72369566fadb2f8bdb0d6aee9b533f0, source pin 568cb5e0aefb79110eb391516dc8bb940204938e.

```sh
d=/tmp/x230; m=runs/X230-heldout-001/source-manifest.json
# Download the exact paths in the manifest from its immutable publisher revision, name by basename.
python -m tools.x230_project "$d/source" "$m" "$d/proj"
python -m tools.x226_index "$d/proj/visible.json" "$m" "$d/index"
for mode in clean crash; do python -m tools.x230_run "$d/index" "$m" "$d/$mode" "$mode"; done
python -m tools.x230_audit "$d/source" "$m" "$d" "$d/audit.json"
```
