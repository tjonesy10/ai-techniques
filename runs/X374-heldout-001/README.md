# X374: Compact next-activity predictors on real public agent trajectories

[Preregistered protocol](../../docs/trajectory-next-activity-protocol.md). All 52 pinned compressed source hashes verified; one initially unavailable trace was successfully retrieved using the same immutable revision and SHA, not replaced. 32 training traces, 16 held-out, 4 transfer. Only publisher event categories and tool names, never message text, grades or actions. Previous task exposure; new prediction target. No model inference.

| Method | Held-out pooled | Transfer pooled |
|---|---:|---:|
| Marginal | 31.73% | 10.50% |
| Persistence | 29.11% | 22.06% |
| First-order FSM | 40.51% | 25.66% |
| Variable order (support 5) | 40.39% | 28.95% |

Held-out 6,915 transitions, transfer 943; first-order FSM clears both marginal-comparison gates; variable order misses +2pp held-out gate, passes transfer non-regression. Held macro 35.12% FSM, 35.86% variable, 25.59% marginal; transfer macro 25.10%, 27.52%, 9.92% respectively. Independent audit reconstructs all 31,432 predictions and rejects 8 deliberate corruptions. 130 states, 1,428 pair states; combined model count file 482,914 bytes. Measured process CPU 0.810s predictor, 0.913s independent audit; peak RSS 49,132 and 46,376 KiB. Download time separate, no full language model or wall power. A predicted next call is not a checked decision, authorized action, or success forecast. Keep simple FSM provisionally; transfer alone does not rescue the variable-order adoption gate.

Reproduce using [manifest](source-manifest.json) with exact original files, frozen predictor and auditor. Detailed derived [report](report.json), [audit](audit.json), deterministic hashes of full receipts and model counts in [reproduction-hashes.json](reproduction-hashes.json) (large files reproducible, not redistributed).
