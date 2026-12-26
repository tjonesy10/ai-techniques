# X299: released LoopedWSP graph specialist — gate passed

The [frozen experiment](../../docs/looped-wsp-graph-protocol.md) used the author's pinned graph checkpoint and sparse NumPy runner. All 80 directed graph cases across 4–32 nodes matched BFS at nominal, 2×, and 4× recurrence. All 34 unreachable cases correct. All 40 order pairs agreed. Independent dense nominal logits exactly matched sparse logits on this sample (maximum absolute delta 0). The graph checkpoint has 6,966 total weights, 642 actual nonzeros, 19,496 packed NPZ bytes; note this excludes runtime/JSON. Independent Bellman-Ford verified true labels and aggregates for all cases, 240 sparse and 80 dense readouts; a deliberately wrong label contradicted recomputation. Five malformed inputs were rejected by the external typed checker, not neural inference. Repeat row bytes identical.

| Metric | Result |
|---|---:|
| Nominal, extended exactness | 80/80 each |
| Unreachable detection | 34/34 |
| Order robustness | 40/40 pairs |
| Dense nominal agreement | 80/80 |
| Exact typed checker + BFS | 0.003757 s |
| Sparse nominal forward | 1.102864 s |
| Dense nominal forward | 0.735663 s |
| Additional 2R/4R forwards | 6.534129 s |
| Full CPU / wall | 8.394 / 8.403 s |
| Peak process RSS | 24,964 KiB |

The ordinary exact algorithm was ~294× faster on this workload; timing boundary excludes source load and token generation for both, while exact baseline includes contract checks. No power, paid compute, training, or free-text capability assessed. Together with [X298](../X298-heldout-001/README.md), this supports the existence of exact small analytically written neural specialists, not an advantage over normal exact computation. The source paper's maze-size claims and builder success are not reproduced by this experiment. Next compare constrained programming/routing and generalization to other typed tasks at equal quality and total costs.

[Report](report.json) · [Audit](audit.json) · [Receipts](rows.jsonl)
