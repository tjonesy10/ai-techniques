# Minico M2.1: learning to stop under a compute budget

Reviewed 2026-12-28. Maintainer's source: [release thread](https://threadreaderapp.com/thread/2137220353466503575.html). Primary sources: [M2.1 model card at 5da5765](https://huggingface.co/Mincofficial/Minico-M2.1-1.7B/blob/5da5765a1c6f0e61ff2900a25513aa1c34467612/README.md), [M2 parent at 70895d0](https://huggingface.co/Mincofficial/Minico-M2-1.7B/blob/70895d0acd87348ee0e38bd2a60c431a633ed956/README.md), [GGUF card at 6be0a2d](https://huggingface.co/Mincofficial/Minico-M2.1-1.7B-GGUF/blob/6be0a2d192e956ad2137a7c339e837c1c6c14c57/README.md). Cards and license were fetched, not weights or executable code. The following numbers are creator-reported, not lab measurements.

## Mechanism and measured tradeoff

M2.1 preserves the LFM3-1.7B-derived architecture and tokenizer. Its authors merge a rank-64 LoRA trained on M2's own reasoning with periodic approximate token-count annotations and a finish cue, plus a separate rank-8 identity adapter. Count checks occur nominally every 2,000 thinking tokens; 90% of medium-effort estimates were within 25% of actual count. This is learned self-monitoring, not an exact counter or enforced budget. A runtime should count actual tokens and reserve sufficient output space for a final answer or explicit abstention.

| Full-precision setting | Long-cap macro score | Mean generated tokens | Cutoff | Short-cap macro score | Mean generated tokens | Cutoff |
|---|---:|---:|---:|---:|---:|---:|
| LFM3-1.7B | 73.4 | 8,683 | 11.2% | 63.8 | 6,369 | 26.6% |
| M2 default | 75.5 | 6,931 | 5.2% | 69.2 | 5,426 | 18.2% |
| M2.1 low | 68.1 | 2,653 | 0.6% | 67.8 | 2,544 | 1.2% |
| M2.1 medium | 72.2 | 5,070 | 0.4% | 70.7 | 4,870 | 4.6% |
| M2.1 high | 75.2 | 7,935 | 3.2% | 68.2 | 6,447 | 19.8% |

591 questions across eight equally weighted benchmarks; two attempts per question for these models. Long caps are 32k/16k, short caps 16k/8k across benchmark groups. Medium's long-cap difference versus base is -1.1pp (95% CI -3.5 to +1.2), with 42% fewer generated tokens; not proof of equivalence. Under the shorter cap the reported difference is +7.0pp (CI +4.1 to +10.0), with 24% fewer tokens. At a common 2k retrospective output cap the reported scores are 56.9 low, 32.5 medium, and 28.6 base; this counts over-budget outputs as wrong, not an actual new 2k generation run.

Important controls: the base was tested in MLX on Mac, while M2 and M2.1 in the new comparison ran in vLLM on a cloud GPU. Templates differ; the earlier M2 card indicates that its effort prompt alone cut base-model output by about 15%. AIME and GPQA were used during parent M2 development. Chat, tool and agent performance were not retested. The larger cap favors M2 over default M2.1 by 3.2pp. No training-cost, real CPU-seconds per success, or operating-power conclusion follows.

## Candidate for the small-model worker

The [GGUF release](https://huggingface.co/Mincofficial/Minico-M2.1-1.7B-GGUF/tree/6be0a2d192e956ad2137a7c339e837c1c6c14c57) publishes Q4_K_M (1,099,628,736 bytes, SHA256 `0e6f36d8107d553932ed56c4b5f8d045e5b0981dfc3f20b07569d136f04240db`), Q6_K (recommended, 1,427,639,232 bytes, `77e6ac99f54f7c0fe001a372d51f95f63dd8cac3b1e96b844e705686a7b2c835`), Q8 and F16. Author's Q4 laptop benchmark is about 98 tokens/s on M5 MacBook Air; full-precision accuracy does **not** establish quantized quality. These are file sizes, not peak RAM. The pinned [license](https://huggingface.co/Mincofficial/Minico-M2.1-1.7B/blob/5da5765a1c6f0e61ff2900a25513aa1c34467612/LICENSE) uses a $10M annual revenue threshold for commercial rights; not a blanket unrestricted commercial license. Keep evaluation noncommercial and verify applicability before enterprise use. Use a reviewed native runtime with LFM3 support; do not enable remote model code. Preserve the embedded template, actual weight/runtime hashes and separate model-estimated versus tokenizer-counted budgets. M2.1's effort names differ from M2's.

## Proposed evaluation (not run or preregistered)

This is relevant to [tiny-model work](tiny-model-improvement.md), [Inkling stopping](community-model-surgery.md), and [persistent worker](persistent-worker-milestone.md). Compare M2.1 with parent M2, LFM3 and the existing Dory/Inkling backends without assuming any proprietary or full-precision score transfers.

- First verify supported runtime and quantized checkpoint checksums; use equal precision, fresh text/structured tasks, identical context and hard output caps. Same base and effort instruction controls isolate prompt from trained intervention. Compare model's native template and matched prompt counterfactual explicitly.
- Choose a held-out set of verified math, constrained tool proposals, missing-premise/clarification and short multi-step tasks, avoiding development questions and training traces. Freeze the cohort, sampling seeds, resource limit and scorer before runs.
- Compare low/medium/high and a deterministic external budget controller. Include simple exact solver and no-reasoning baselines where applicable. Require an independently correct, well-formed final answer; truncation, unfinished thoughts, invalid calls and abstention must be reported distinctly.
- Report actual elapsed and CPU seconds, peak process memory, prompts and generated tokens, retries/verification, and cost per independently accepted result at matched success coverage. Check whether learned counting is calibrated on longer traces; enforce hard cap externally irrespective of the model's estimates.
- Candidate becomes a worker only if it improves the held-out correctness/cost tradeoff without worse unsafe proposals or premature completion. Otherwise retain the simpler baseline. Do not claim a general intelligence gain or energy savings from token counts.

