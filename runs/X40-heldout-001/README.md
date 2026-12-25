# X40: Preserving work after a completed move

Registered before source retrieval in `54761082db9282e4fb9405a6f6c46f2c720a942d`. See [protocol](../../docs/plan-repair-proving-ground.md) and [source manifest](source-manifest.json). Source: [PlanBench](https://arxiv.org/abs/2206.10498v4), pinned original Blocksworld problem definitions; no third-party execution. Independent oracle uses physical stack transitions, not the candidate STRIPS parser or regression.

16 disjoint instances, 30 checkpoints, all 189 legal two-action nonidentity disturbances.

| Policy | Valid | Optimal | Reused candidate | Expanded | Suffix tests | Total ms |
|---|---:|---:|---:|---:|---:|---:|
| Fresh BFS | 189 | 189 | 0 | 17,222 | 0 | 78.19 |
| Checked whole | 189 | 189 | 6 | 17,052 | 189 | 76.18 |
| Checked tail | 189 | 189 | 37 | 15,297 | 1,283 | 69.27 |
| Bounded bridge | 189 | 178 | 189 | 701 | 12,449 | 6.31 |

All plans independently replayed and compared with exact optimal length. The bridge was roughly 12.4x faster than fresh in this fixed-order CPU timing but 11 cases were two actions longer (22 total excess). The registered no-regret efficiency criterion therefore fails for bridge. Tail retained optimality in this slice, with modest descriptive timing improvement; do not generalize optimality. Reuse includes an empty suffix (a bridge may reach goal directly); expanded counts exclude condition tests, shown separately. Two corrupt log controls rejected. These are correlated, intentionally small, reversible events; no model, real-world actions, or energy. A next exact variant should use bridge cost as incumbent, prune only with an admissible bound, and prove no shorter path before release.

Reconstruct original outcome log with `cat outcomes-part-*.jsonl > outcomes.jsonl`; check against [manifest](outcomes-manifest.json). Run evaluator/independent verifier with pinned source file names and hashes in the source manifest. Supplementary tests cover regression equivalence on all 16 small states and repair when work becomes obsolete or preconditions change.
