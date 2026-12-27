# X372: Actual revision-aware small-reader inference

Frozen [protocol](../../docs/factconsolidation-small-reader-protocol.md), six primary same-source FactConsolidation multi-hop question pairs (two each 32K/64K/262K), actual Dory2.0-4B one-loop and Inkling 2 Mini native three-loop pinned compressed checkpoints. Three evidence modes, two reversed label orders; 72 actual probe forwards, 36 complete case/mode/backend pairs. Independent auditor reproduced logits-derived answers and rejected 36 corrupted answer receipts. Source records and full raw prompts not redistributed.

| Backend | Current correct | Refresh correct | No facts correct | Current forward CPU s | Refresh CPU s | No facts CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Dory | 6/6 | 6/6 | 4/6 | 263.956 | 238.039 | 133.141 |
| Inkling | 6/6 | 6/6 | 4/6 | 1494.005 | 1446.517 | 997.781 |

Current reference-object availability 5/6 vs refresh 2/6, none 0/6. Both models tie current/refresh on answer accuracy despite this difference; evidence availability is not faithful use. Current vs no evidence yields two wins, no losses each; current vs refresh yields none. Both meet 3/4 gates, failing preregistered two-correct improvement vs refresh. Mean gold probabilities current/refresh/none Dory .918/.782/.507, Inkling .560/.532/.507. Reversed-order gaps .104/.229/.675 Dory, .804/.813/.815 Inkling. Averaging scores across orders can hide large individual-order instability. These are binary forced-choice diagnostics, not open-ended answer quality.

Outer CPU/wall/peak RSS Dory 638.889s/113.848s/3,022,096 KiB, Inkling 3950.824s/802.686s/6,863,344 KiB. Separate checksum CPU 31.618s; independent audit 2.141s. Per-arm CPU is actual forward process time, excluding shared load, checksum and reference scoring. Both current arms require more CPU per correct answer than refresh: Dory 43.99 vs 39.67; Inkling 249.00 vs 241.09. No superiority or deployment recommendation. Six non-independent structurally selected cases, previous aggregate results, shared synthetic grammar; cannot infer broad accuracy.

See [report](report.json), [model pins](checksum.json), [manifest](manifest.json), [Dory receipt](dory1-result.json), [Inkling receipt](inkling3-result.json), [protocol](../../docs/factconsolidation-small-reader-protocol.md) for exact prompts reconstruction and run instructions.
