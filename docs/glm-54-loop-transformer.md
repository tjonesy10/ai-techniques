# GLM-5.4: dual-bank looped mixture of experts

Maintainer supplied [zai-org/GLM-5.4](https://huggingface.co/zai-org/GLM-5.4). Primary publisher [developer overview](https://docs.z.ai/guides/llm/glm-5.4?check=20261124), [model card and configuration at pinned revision](https://huggingface.co/zai-org/GLM-5.4/tree/e123c583d8cea643b7fec941d9b4b925a4ca4c2b), and [SGLang deployment documentation](https://docs.sglang.io/cookbook/autoregressive/GLM/GLM-5.4) reviewed December 26, 2026. The linked GLM-5 technical report is for the earlier model family; do not attribute 5.4-specific results to it. API metadata reports 753,985,860,610 total tensor parameters, ungated, license tagged "other"; inspect actual governing terms before any use. No weights downloaded, model code installed or inference performed.

## Architecture and what is shared

The pinned configuration has 78 distinct language layers split 26 prelude / 28 recurrent / 24 coda, with two passes of the middle block: 106 executed layer slots instead of 78. It is a dense-first, sparse-MoE model (256 routed experts, top 8 plus one shared). SGLang describes approximately 744B target parameters (754B with the next-token draft module), 42B physical active and 56B compute-equivalent active parameters. Active parameters are not resident weights or a complete FLOP measurement.

Four complementary mechanisms:
- **Retrofitted recurrence:** continued training of an existing backbone, not naive second-pass execution of a frozen checkpoint. Learned token-dependent gates regulate first and second pass contributions. The published configuration has a fixed two cycles; dynamic per-token loop counts are future research, not established behavior. In contrast, ELR trains for adjustable per-request depth.
- **Dual-bank latent attention:** the first pass retains long-range latent KV. The second uses that bank and its own 128-token recent KV bank; the same position can occur in both banks with different states. Retain bank identity, positional state and output quality rather than deduplicate by token address alone. This differs from ELR's final-loop overwrite and TALA's token-derived shared latent architecture.
- **Sparse-index reuse:** DeepSeek Sparse Attention selects up to 2,048 positions, with cross-loop reuse of the first pass's indices. Sparse indexed reads do not eliminate all storage or prove exact recall; reused indices can become stale when the second pass changes retrieval intent.
- **In-checkpoint speculative draft:** separate NextN multi-token prediction module included with checkpoint. Measure acceptance, rollback, extra state and actual latency. It is not the same as self-speculation using one ELR checkpoint at fewer passes.

## Published evidence and limits

Z.ai reports a controlled 30B iso-parameter comparison after 200K-context supervised fine-tuning, with approximately 10% more training compute for the looped variant. Most reported average output-length reductions are 10–14%, citing GPQA-Diamond and MMLU-Pro; gains are concentrated in longer reasoning. The publisher describes testing 1B, 4B, 30B and ~750B scales, but does not establish universal gains, equal training or inference cost across all comparisons, or a specific local edge runtime. The publisher openly notes lengthy reasoning trajectories on some tasks. The advertised 2T–3T-class capability is not a matched system-level verification. Developer docs include service throughput up to 200 tok/s in off-peak periods and 70–80 at peak; these are provider-side numbers, not comparable to a local machine. No precise coding accuracy gain is inferred from qualitative examples.

SGLang quotes a roughly 727 GiB MXFP8 checkpoint and ~434 GiB mixed NVFP4 alternative, with multi-GPU serving examples. Three warm, near-million-token needle-recall TTFT examples span 46.93–59.96 s on 4–8 B300/GB300 accelerators (different topologies). Those are selected exact-recall/system results, not proof of sustained multi-query or agentic quality. Runtime documentation also warns of nondeterministic top-K tie handling on some kernels.

## Illustrative memory and compute accounting

Compare homogeneous latent-cache slots only for a sequence length N, ignoring each vector's width, index banks, quantization metadata, allocators, temporary states, draft, weights, and transfers:

- Sequential first-pass target: 78×N slots.
- Naive full cache for both passes: 106×N.
- Dual bank: 78×N + 28×min(N,128). At N=1,048,576, this is 81,792,512 slots versus 111,149,056 for two full banks (~26.4% less). Additional slots relative to 78×N are only ~0.0044%, **not actual peak RAM**. At N=128, the dual bank costs the same as full caching. These are allocation-model calculations, not measured throughput or exact physical allocation of a distributed engine.
- The published active-parameter proxy ratio 56/42 = 1.33, combined with the distinct 30B 10–14% shorter-output observation, would imply 1.15–1.20× decode active-parameter-token work **if both held on one identical workload**. They do not come from the same model comparison, so this is a sensitivity illustration, not a measured speed/cost or claim of inefficiency. Reducing output tokens need not offset deeper compute.

## Candidate experiments

1. **Small text looped backbone**: test a full per-pass cache, first-pass shared only, last-pass only, and first-pass plus a short independent second-pass bank. Compare exact retrieval on repeated context, changed query, difficult cross-hop and delayed revision; use independently trained or verified compatible models and separate warm/cold costs.
2. **Index reuse**: fixed first-pass top-K versus re-query versus cheap conditional refresh, including near ties and changed second-pass query. Log missed target mass, exact answer, index/attention/transfer work, complete cost. Distinguish a numerical trace proxy from actual trained model results.
3. **Retrofitted recurrence**: compare gated reuse and ungated naive passes under matched data, parameter and compute budgets. Do not retrain a flagship. Small compatible checkpoints, source availability and license first.
4. **Composition and workload gate**: compare dual-bank and TALA/ELR alternatives at matched accuracy/coverage, include timeouts, long-context repeated queries and independent task completion, enforce loop/model/precision/cache identity and authorization. Keep power measurement deferred.

Small local experiments should isolate the pattern rather than try to deploy a 754B model. Our next aim is genuine cost per verified completion rather than peak benchmark or throughput.
