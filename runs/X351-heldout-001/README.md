# X351: Archived world-model payoff and policy fidelity

[Frozen protocol](../../docs/world-model-payoff-fidelity-protocol.md). 60 actual previously generated artifacts from [World Model Suite](https://github.com/GaganaMD/world-model-suite/tree/b5cafd881ad8ce0c46d7d35e60796b30463d3995), MIT, Djaffal et al. ([paper](https://arxiv.org/abs/2611.14419v1)). Four fixed games, five models, three runs. JSON only, no generated program executed or graph unpickled. Reanalysis, not fresh LLM inference and not a replication of authors' structural lane.

| Group | N | Mechanical | Direct | Label-free ordinal | Label-free BR | Label-free Nash | Exact-name coverage | Exact-name ordinal | Exact-name BR | Split but ordinal equivalent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 60 | 60 | 52 | 46 | 50 | 50 | 52 | 46 | 50 | 25 |
| G1 | 15 | 15 | 13 | 12 | 12 | 12 | 13 | 12 | 12 | 10 |
| G5 | 15 | 15 | 14 | 13 | 13 | 13 | 14 | 13 | 13 | 8 |
| G7 | 15 | 15 | 13 | 13 | 13 | 13 | 13 | 13 | 13 | 5 |
| G8 | 15 | 15 | 12 | 8 | 12 | 12 | 12 | 8 | 12 | 2 |
| claude_opus_5 | 12 | 12 | 7 | 7 | 7 | 7 | 7 | 7 | 7 | 6 |
| deepseek_v4_flash | 12 | 12 | 11 | 10 | 11 | 11 | 11 | 10 | 11 | 8 |
| gpt_5_6_sol | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 4 |
| llama_3_3_70b | 12 | 12 | 10 | 5 | 8 | 8 | 10 | 5 | 8 | 0 |
| qwen_3_8_27b | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 7 |
| Exclude preview | 59 | 59 | 51 | 45 | 49 | 49 | 51 | 45 | 49 | 24 |

Label-free scores are existential across permutations, not proof the named actions have the right meaning. Exact-name scores use fixed aliases and original player order. Unsupported direct interfaces are not necessarily incorrect: multi-step, hidden actions or alternate abstractions may require a richer observation-aware policy comparison. Raw terminal count mismatch can reflect harmless granularity, as shown by the split-equivalent column. Pure Nash sets verified via separate unilateral regret computation. Mechanical validity is independently checked, not identical to source Lane 1. Reasons: {'direct': 52, 'extra_decisions': 4, 'nondeterminism': 1, 'action_support': 3}. Exact payoff magnitudes not constrained; ordinal comparisons cover all cells. No real-world agent outcome or safety claim.

Frozen descriptive gates 4/4: all_classified: pass, direct_coverage: pass, mechanical_gap: pass, granularity: pass. Total policy CPU 0.0799s, median 0.291 ms/artifact, excludes loading/download and audit. Audit binds source blobs and all results, independent Nash computation and corrupted output rejection. One schema example inspected before freeze; sensitivity excludes it.

[Source manifest](manifest.json) · [Report](report.json) · [Derived rows](rows.jsonl) · [Audit](audit.json)
