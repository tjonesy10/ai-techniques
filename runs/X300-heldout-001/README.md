# X300: three released neural specialists in one typed pipeline

The frozen [protocol](../../docs/wsp-composition-protocol.md) chained the actual author-written chain, graph and parity transformers. The predicted chain value selected the graph source and the predicted graph distance became parity input; no oracle labels were injected into clean downstream stages. All 48 clean traces were exact. Across 144 controlled, in-range corruptions of the chain value, distance or final parity, final-answer-only scoring would accept 42 incorrect traces (29.2%). Exact stage-wise checking rejected all 144. These are induced faults, not a natural model error-rate estimate.

| Metric | Result |
|---|---:|
| Clean full trace / final answer | 48/48 each |
| Incorrect traces hidden by final-only scoring | 42/144 |
| Incorrect traces accepted by exact stage checking | 0/144 |
| Ordinary exact pipeline | 0.002748 s |
| Released neural pipeline | 0.539884 s |
| Additional exact checking | 0.002089 s |
| Fault downstream forwards | 0.588012 s |
| Full CPU / wall | 1.157 / 1.158 s |
| Peak RSS | 26,188 KiB |

Ordinary exact code was ~196× faster for the clean pipeline, excluding startup. A concurrent pinned model download was active during these short timings, so regard the ratio as descriptive, not isolated hardware throughput. Independent audit passed; all receipt bytes matched the repeat. A separate post-run descriptive check confirmed the 144 downstream readouts (48 graph and 96 parity), with hidden faults by site 31 chain, 11 graph, 0 final. No power, training, real user workflows, or general language interface. A first invocation stopped on the incorrect source path before loading; reran unchanged with the repository's actual weights subdirectory matching all hashes. The result supports typed composition and verifying intermediate outputs, not the efficiency of neural implementations when classical exact algorithms suffice.

[Report](report.json) · [Receipts](rows.jsonl) · [Audit](audit.json) · [Post-run fault replay](fault_replay.json)
