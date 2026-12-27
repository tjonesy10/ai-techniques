# Route memory by job, and revise it against evidence

Reviewed primary preprints on 2026-12-27; source-reported, not reproduced.

## ReHarness: revise the lesson, preserve the observation

[Recurrent Harness for Agentic Continual Learning](https://arxiv.org/abs/2610.12668v1), Tables 1, 2, 4 and §§4–6, uses a fixed language model to retrieve five relevant reflections, execute the task, write a new reflection and revisit retrieved reflections against their original trajectory. The later trajectory identifies a problem but should not be retroactively attributed to the earlier source. The raw trajectory archive remains.

Across three benchmark families and three frontier backbones, mean normalized gain over stateless is 0.240, versus Top-K Raw 0.168 and Full Raw 0.164. CL-Bench first-after-shift gain averages 0.015 vs Full Raw 0.010. Later adaptation gain 0.241 vs 0.232. Noisy feedback weakens revision; poker is a counterexample. The source claim audit uses GPT-5.6-Sol, not exact truth checking; grounding 95.3–98.7%, leakage 0.8–2.1%, unsupported 0.5–2.6%.

The budget comparison is especially important:

| One all-task CL-Bench Claude rollout | Total tokens | Approximate API cost |
|---|---:|---:|
| Top-K Raw | 52.66M | $85 |
| ReHarness | 41.57M | $254 |
| Full Raw | 142.12M | $314 |

More expensive output tokens and different cache usage make ReHarness three times the estimated Top-K Raw cost despite fewer total tokens. Use per-accepted-outcome cost, not token count alone. It is not an on-device small-model experiment.

## Routed CL: isolate heterogeneous memory

[Routed Continual Learning](https://arxiv.org/abs/2610.38796v1), Tables 1, 6–8, uses five available memory systems plus an LLM router selecting a state cluster and its representation. Context Memory Adapter binds a restricted schema to observed feedback; it injects an advisory, never acts in the environment. 398 instances (301 CL-Bench + 97 banking knowledge), five matching interleavings per model, 100K token histories. Each rollout uses one model for actor/router/writer.

| Model | Global ICL reward / estimated USD | Routed ICL | Routed CL |
|---|---:|---:|---:|
| Gemini 3.7 Flash | -0.030 / 200.14 | 0.211 / 91.31 | 0.213 / 61.08 |
| GPT-5.6 Sol | 0.168 / 456.22 | 0.387 / 170.40 | 0.464 / 125.99 |
| Opus 4.7 | 0.092 / 708.78 | 0.209 / 212.37 | 0.243 / 222.72 |
| Opus 5 | 0.169 / 914.36 | 0.340 / 424.54 | 0.401 / 316.61 |

Mean normalized reward gains vs stateless: global 0.015, routed ICL 0.222, routed CL 0.280. Most improvement comes from partitioning; switching representations adds more on some tasks. Routing already selective ReasoningBank raised costs 8–29% without consistent reward gains. Oracle mapping (privileged source identity) still improves all four models. No evidence for concurrent writes, stale-state reads, cross-model sharing or privacy/authorization; context caps per cluster permit larger total retained histories, and API price estimates are not power or end-to-end dollar expenditure.

## Reusable code versus prose

[SpeedRunner](https://arxiv.org/abs/2608.11338v1), §5 and Appendix G.2, uses a coding-agent sleep stage to inspect old traces and refactor executable skills. In simulated BabyAI with GPT-5.4-mini it moves from about 67% ReAct performance to near perfect, one-eighth baseline output-token use. 200 training traces, 30 fixed held-out episodes, three seeds. However, Qwen in ScienceWorld and Gemini across the tested benchmarks perform worse than prose OPO on final success despite lower token use. Output token cost is not full training and runtime cost; embodied simulation evidence is secondary here. No costly software-engineering benchmarks evaluated.

## Implication for a text-first system

Scope memory by *job, authority, schema version and provenance* before choosing a neural or symbolic representation. Scope is not a learned guess about request similarity. A model may suggest routing; enforce identity and permissions outside it. Correction should create revision events, never overwrite raw source bytes. For a new task, retrieve useful relevant procedures, revalidate guard conditions, then run exact skills when feasible; uncertain or novel work may need a model, independent tests, and an explicit abstention. Use a finite memory library before learning a router: raw recent history, episodic retrieval, typed time-indexed state, verified skill procedures, and fitted predictors. Compare fixed routing, cheap learned routing, and fully neural routing at matched task streams including stale rules and adversarial negatives. Account for all writes, reads, revisions, verifier calls, training, memory, and human review. Start with cheap scope keys and explicit revision receipts, not additional unrestricted agents.

Local [X335](../runs/X335-dev-001/README.md) shows why a stale procedure family is expensive; X337 tests global screening and an independent release witness. [X334](../runs/X334-dev-001/README.md) shows where a model can read facts and deterministic code can compose them. Source code lookup returned no indexed repositories or replications for these three papers; no downloads claimed.
