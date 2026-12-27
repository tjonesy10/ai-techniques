# X352: Auditing stochastic outcome distributions

[Frozen protocol](../../docs/world-model-stochastic-fidelity-protocol.md). 45 actual previously generated JSON artifacts from [World Model Suite](https://github.com/GaganaMD/world-model-suite/tree/b5cafd881ad8ce0c46d7d35e60796b30463d3995), MIT, Djaffal et al. ([paper](https://arxiv.org/abs/2611.14419v1)). Dice, coin, soccer games; five models and three runs. No new model inference or third-party generated code execution.

| Group | N | Mechanical | Direct | Label-free distribution | Label-free signed mean | Label-free mean only | Exact-name coverage | Exact distribution | Exact mean | Zero-sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 45 | 45 | 40 | 29 | 35 | 6 | 37 | 26 | 32 | 36 |
| G2 | 15 | 15 | 13 | 9 | 11 | 2 | 13 | 9 | 11 | 13 |
| G3 | 15 | 15 | 14 | 10 | 14 | 4 | 14 | 10 | 14 | 13 |
| G4 | 15 | 15 | 13 | 10 | 10 | 0 | 10 | 7 | 7 | 10 |
| claude_opus_5 | 9 | 9 | 7 | 7 | 7 | 0 | 7 | 7 | 7 | 7 |
| deepseek_v4_flash | 9 | 9 | 9 | 7 | 8 | 1 | 9 | 7 | 8 | 9 |
| gpt_5_6_sol | 9 | 9 | 9 | 9 | 9 | 0 | 6 | 6 | 6 | 9 |
| llama_3_3_70b | 9 | 9 | 8 | 0 | 4 | 4 | 8 | 0 | 4 | 4 |
| qwen_3_8_27b | 9 | 9 | 7 | 6 | 7 | 1 | 7 | 6 | 7 | 7 |

All 45 pass independent mechanical validation; 40 can be reduced to a direct outcome matrix. On those 40, 35 match expected signed outcome but only 29 match the distribution after label-free alignment. Six are mean-correct but distribution-wrong, including two dice and four coin artifacts. The worst minimum maximum total variation is 1.000. This comparison concerns terminal reward signs, not raw numerical expected rewards. The distinct optimal alignments for mean and distribution are upper bounds, not proof of semantic label fidelity. Exact-name coverage is 37; 26 match distributions. Unsupported models may require richer policy comparison rather than being wrong; reasons: {'direct': 40, 'extra_decisions': 3, 'action_support': 2}. Source-generated worlds may have incorrect stochastic branching even when expected outcome appears correct. Independent iterative traversal checks terminal mass and reward classes, reference enumeration checks dice, coin and penalty, deliberate corrupted result rejected.

Frozen descriptive gates 4/4: all_classified: pass, direct_coverage: pass, mean_hides_error: pass, mechanical_gap: pass. CPU time 0.0272s, median 0.275 ms/artifact; evaluation only, excludes I/O and audit. No energy measurement, no general POSG equivalence or safety claim.

[Manifest](manifest.json) · [Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
