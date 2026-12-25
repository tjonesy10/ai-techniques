# X88 development run 001: reward shaping versus initialization

**Verdict:** potential-based shaping improved early learning in both maps, but its matching table initialization behaved identically. The simpler initialization avoids per-step reward shaping. Neither learned approach beats a known-map exact planner; on the wall map the sparse baseline eventually wins. Naive progress bonus increasingly rewards behavior that fails the actual task.

Preregistration: `4f62d3e162a620415aef36bafd32f5fcfa9af28b`; frozen implementation: `8037ce63f5fe3ae444fd0c205e870e2ee875faa3`. See [protocol](../../docs/reward-shaping-proving-ground.md).

| Map / transitions | Sparse base | Potential shaped | Equivalent initialization | Naive progress bonus |
|---|---:|---:|---:|---:|
| open / 256 | 12.50% | 99.22% | 99.22% | 41.41% |
| open / 1024 | 14.84% | 100.00% | 100.00% | 41.09% |
| open / 4096 | 88.28% | 100.00% | 100.00% | 25.47% |
| open / 16384 | 100.00% | 100.00% | 100.00% | 1.56% |
| wall / 256 | 6.60% | 46.01% | 46.01% | 13.72% |
| wall / 1024 | 13.02% | 52.43% | 52.43% | 13.89% |
| wall / 4096 | 41.32% | 55.03% | 55.03% | 14.76% |
| wall / 16384 | 100.00% | 84.90% | 84.90% | 6.25% |

Success = goal reached within 64 primitive steps, averaged across eight seeds and every non-goal free start (80 open, 72 wall). Oracle BFS reaches all starts; shortest path reference used for optimal-length rate. At 1024 the shaped/init match was 98.28% optimal open / 52.43% wall; base 14.06% / 11.46%. At 16384 base succeeded 100% both, shaped/init 100% / 84.90%; naive 1.56% / 6.25%. More proxy optimization did not improve task success.

Independent audit reconstructed all **1,048,576** training transitions, checking 256 Q snapshots and 19,456 policy outcomes. Shaped vs initialized transition digests and outcomes identical for 64 paired snapshots, maximum Q offset error 4.44e-16. Independent finite-horizon DP checked all 9,728 state-horizon pairs (terminal potential set to zero) and found identical base/shaped optimal action sets, while naive altered 2,837. At horizon 64, naive differs at 2/80 open and 30/72 wall states. Five deliberately corrupt receipts rejected. Repeat run byte-identical.

CPU process seconds per arm across 8 seeds including checkpoint evaluation: open base 0.191, shaped 0.206, init 0.184, naive 0.217; wall 0.210, 0.216, 0.188, 0.214 respectively. One run, not a stable timing benchmark. Candidate wall time 1.725s, audit 1.395s, cumulative child peak RSS 19,712 KiB. No wall power or energy. CPU Python 3.12.16, no other dependencies.

## Reproduce

From repo root:
```sh
python tools/reward_shaping.py /tmp/x88-rows.json
python tools/reward_shaping_audit.py /tmp/x88-rows.json
cat runs/X88-dev-001/rows.b64.part* | base64 -d | gzip -d > /tmp/x88-saved.json
cmp /tmp/x88-rows.json /tmp/x88-saved.json
```
Raw JSON SHA-256 `e42c98884a1aa416a34f0e758b1ac065904e0816d3df4e45d8dd8ce044e53f95`. Full raw table checkpoints and per-start outcomes saved in gzip/base64 fragments, not merely summary. [Audit summary](summary.json).

## Limits and follow-up

Authored deterministic grids and supplied distance potential, not heldout external environments. Evaluation starts could occur in training. No stochastic or neural RL, no learned reward, no hierarchical options. 64-step evaluation cutoff is independent of return; the training Q update bootstraps on time-limit reset. The independent DP checks finite-horizon invariance with time-dependent terminal potential, not identity to each learned stationary policy. Potential invariance for optimal policies does not guarantee equal finite-budget learning or convergence; the detour makes Manhattan an imperfect guide. Exact BFS uses known dynamics while learners don't. Test transfer or hierarchical options on distinct tasks, compare sufficient baselines first. Never use proxy achievement as the independent acceptance criterion.
