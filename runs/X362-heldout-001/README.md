# X362: Explicit causal rules and counterfactual text worlds

[Protocol](../../docs/counterfactual-rule-world-protocol.md) · [Source hashes](source-manifest.json) · [Full report](report.json) · [Audit](audit.json)

A bounded first-party parser reconstructs deterministic Boolean rules from the original 1,200 CounterBench prompts. The frozen solver enumerates root assignments compatible with observations, intervenes, and recomputes descendants. Main conditions on factual treatment being true; observation-only does not assume that from the phrasing. Neither reads reference labels or source metadata to predict. Compare a noncausal clamping baseline and forced weighted majority.

| Group | Parsed | Always no correct | Main correct/determinate | Observation-only correct/determinate | Clamp correct/determinate | Interpretation changes |
|---|---:|---:|---:|---:|---:|---:|
| all | 1185/1200 | 605 | 980/1025 (95.6%) | 1115/1175 (94.9%) | 1060/1165 (91.0%) | 150 |
| backdoor | 195/200 | 105 | 170/190 (89.5%) | 170/190 (89.5%) | 110/175 (62.9%) | 0 |
| basic | 250/250 | 125 | 250/250 (100.0%) | 250/250 (100.0%) | 250/250 (100.0%) | 0 |
| conditional | 245/250 | 125 | 85/90 (94.4%) | 220/240 (91.7%) | 225/245 (91.8%) | 150 |
| graph5 | 230/240 | 120 | 190/195 (97.4%) | 225/230 (97.8%) | 210/220 (95.5%) | 35 |
| graph6 | 240/240 | 120 | 200/210 (95.2%) | 225/240 (93.8%) | 210/240 (87.5%) | 30 |
| graph7 | 235/240 | 120 | 190/195 (97.4%) | 225/230 (97.8%) | 215/230 (93.5%) | 35 |
| graph8 | 240/240 | 120 | 200/215 (93.0%) | 220/240 (91.7%) | 210/240 (87.5%) | 25 |
| graph9 | 240/240 | 125 | 200/210 (95.2%) | 220/235 (93.6%) | 215/235 (91.5%) | 25 |
| joint | 250/250 | 125 | 240/250 (96.0%) | 240/250 (96.0%) | 240/250 (96.0%) | 0 |
| nested | 245/250 | 125 | 235/245 (95.9%) | 235/245 (95.9%) | 235/245 (95.9%) | 0 |

Overall: main emitted 1,025 (980 correct, 45 reference disagreements, 160 inconsistent worlds, 15 parse refusals); 95.61% conditional agreement but 81.67% all-case, failing the preregistered 90% gate. Observation-only emitted 1,175 (1,115 correct, 60 disagreements, 10 inconsistent, 15 parse refusals); 94.89% conditional, 92.92% all-case. Naive clamp gave 1,060 correct / 1,200 (88.33%). Always no: 605/1,200. Weighted majority equaled the reported correct counts here and did not recover inconclusive worlds. Parsing refused five cyclic graphs, five nonroot priors, five unknown-variable cases. 150 answer outcomes changed between the two causal interpretations. Main/observation-only cannot be ranked just by conditional agreement: the coverage difference dominates. No post-reveal relabeling or switching treatment assumptions.

Score CPU: 0.947 s (not source-transfer or audit cost), no LLM inference. Independent enumerator verified all 1,185 parsed cases, source identity checked all 1,200 rows, and corrupted receipt rejected. Five of six gates passed including audit.

The dataset is templated, uses nonsense variable names and explicit rules, and does not validate open-world causal inference. Agreement with author labels is not proof of actual causal correctness. The natural-language contrast phrase has competing defensible interpretations; a practical system should clarify rather than silently infer factual treatment. Source metadata was audit-only.

Rows are preserved in 12 contiguous JSON arrays, rows-01.json through rows-12.json. Reassemble in order and serialize sorted-key indent=2 JSON with a trailing newline as rows.json for the frozen audit. No external code execution, model training, paid compute or power measurement.
