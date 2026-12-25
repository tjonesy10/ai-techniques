# X71 — small object induction on ARC training tasks

Object-based representations give a small complementary gain, but coverage remains extremely low. This is development on the training split, **not held-out evaluation** or a reproduction of FairlySymbolic.

| Policy | Correct | Wrong | Abstained | Grid attempts | Object attempts | Parser builds |
|---|---:|---:|---:|---:|---:|---:|
| Copy | 0 | 120 | 0 | 0 | 0 | 0 |
| Grid only | 3 | 0 | 117 | 35,932 | 0 | 0 |
| Object only | 4 | 0 | 116 | 0 | 25,087 | 1,000 |
| Grid then object | 5 | 0 | 115 | 35,932 | 24,845 | 983 |
| Object then grid | 5 | 0 | 115 | 35,308 | 25,087 | 1,000 |
| Grid consensus | 3 | 0 | 117 | 36,840 | 0 | 0 |
| Object consensus | 4 | 0 | 116 | 0 | 25,920 | 1,106 |
| Union consensus | 5 | 0 | 115 | 36,840 | 25,920 | 1,106 |

Grid had 34 exact demo-supported candidates across three tasks; object had 244 across four (two object-only, one grid-only). All five supported tasks had a gold candidate and no conflicting predictions. This does not validate a consensus confidence rule. Most tasks are still outside the hypothesis space. The two fallback orders have equal quality, different operation types, and similar attempts; logical prefix counts are not isolated measured times. Comparing primitive counts alone would hide parsing cost.

Reproduce using the [harness](../../benchmarks/arc_objects/README.md), registered protocol `bc7b8f12a279a62a72979f07d491fe8d1288e544`, frozen implementation `25c935b3d2d48beffe80ce04f27d70a3790f693f`. Source revision and per-task hashes in sources.json; first 120 sorted training filenames, 126 test grids. The candidate process only reads inputs.json; the independent verifier gets labels.json separately. Python 3.12.16, NumPy 2.3.5, CPU. All 36,840 grid and 25,920 object trials, policy costs, parser cache counts and label scoring reproduced through independent tuple and union-find code. Five tests passed and six intentional controls rejected. Exhaustive candidate inner 1.210s, process 1.373s; audit inner 2.461s, process 2.522s; peak child RSS 29,128 KiB. No power measurement.

Copy input grids omitted from compact archived receipts. After preparing data, run:

```sh
python3 runs/X71-dev-001/restore.py /tmp/x71-data/inputs.json > /tmp/x71-restored.json
PYTHONPATH=. python3 benchmarks/arc_objects/verify.py /tmp/x71-restored.json /tmp/x71-data/inputs.json /tmp/x71-data/labels.json
```

Next: extend from static object projections to transformations (local fill, recolor by role, filtering, relative placement, relationships between components) on the training split. Compare marginal coverage and cost at fixed grammar size, then freeze before disjoint evaluation. Do not use X70 evaluation labels for design.
