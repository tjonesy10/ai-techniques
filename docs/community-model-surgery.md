# Community model surgery: expert grafting, pruning, mixed precision and stopping

2026-12-28 source review prompted by [wassname's thread](https://threadreaderapp.com/thread/2137357827916349779.html). The eight leads concern distinct interventions. Results below are authors' reported evaluations or repository metadata, not our measurements. No weights or external code were executed.

## Highest-value candidates for our lab

| Candidate | Mechanism and reported result | What to test |
|---|---|---|
| [ISTA-DASLab Inkling GSQ-RCO](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF) | Gumbel-softmax quantizer and optimized per-tensor precision allocation. 2.75/3.00/3.50 bpw builds: 8.98/9.79/11.43 GB weight files, 83.52/86.83/87.86 task average vs 88.61 original native mixed-precision model, at xhigh effort across AIME25, GPQA-D and LCB v6. Token embeddings remain BF16 on host. | Strong candidate against our IQ1_S checkpoint. File size is not RAM or allocated KV. Match context, effort, stopping, tools and actual task quality. |
| [Caveling-2-Mini](https://huggingface.co/caveman-so/caveling-2-mini-GSQ-RCO-GGUF) | Fine-tunes only 168 attention tensors (2.4% of parameters) while preserving experts/router/loop gates. At xhigh in **native** NVFP4/MXFP8, reports 84.6 vs 83.8 mean across ten suites, 42.6% fewer reasoning tokens and 39.8% fewer total output tokens. 1.68× is estimated TTFA improvement, not measured CPU throughput. | Directly addresses X416 nontermination. Compare native final-answer completion and accepted tool outcomes at equal token/CPU budgets; the GGUF graft (9.28 GB smallest) has fidelity/smoke evidence, not the full native benchmark result. |
| [Trinkling restaurant agent](https://rlkit.github.io/research-in-public/trinkling-order/) | Prunes Inkling 26.4B to 7.4B, then teacher-logit KL repair on general and ordering trajectories. 480 novel simulated orders: 97.3% correct order vs teacher 99.8% on different 5,000 data-generation episodes. Strict order/payment/no rejected calls: 87.7% vs 96.8%. 10% rejected-call episodes; 17 truncated. | Test locally on independent simulations and transfer to new tool schemas. Important missing comparison: untrained pruned model. Teacher had twice reply budget. Same simulated restaurant/customer; not deployment evidence. |

The Trinkling authors' ~$69 estimate comprises ~$54 API and ~$15 rental-equivalent B200 time, excluding their owned 5090 for pruning, serving and agent-side evaluation. Training used 144 GiB GPU memory, so the numerical cost does not establish local feasibility. They kept 4,841 clean trajectories from 5,000 and separated target orders across train/validation/holdout. Stage 2 consumed 410 of 3,859 training conversations. [Dataset](https://huggingface.co/datasets/rlkit/orderagent-sft), [checkpoint](https://huggingface.co/rlkit/trinkling-order): Hugging Face metadata confirms public access at revisions below, but dataset license was absent; inspect license and terms before reuse. Avoid paid training at current authorization.

## Cross-model composition

- [fuse-1 Lite](https://huggingface.co/Akahsizrr/fuse-1-Lite): freezes a 2.70B LFM2.5 host plus 3.02B grafted Qwen experts, with 960 expert slots / 30 layers, top-8 routing and ~2M trainable router/scale parameters. Card reports 55 training examples, 300 steps and ~$3 compute; examples rather than matched benchmark evidence. Conflicting runtime/quantization statements in card; custom code and GGUF architecture, inspect before running. Test host-only, random experts, trained router, same-budget distillation and adapter baseline. No proof of preserved general ability.
- [Transport and Merge](https://arxiv.org/html/2602.05495v2), §4–5: align activation correspondences using optimal transport, map source linear operators into target coordinates, fuse and optionally adapt. On Cantonese CMMLU, 1B target 25.26→27.41 without adaptation→27.44 with adaptation using an 8B donor; Thai MGSM .50→.64→.72. Finance MMLU subsets average .32→.34→.35. Small domain-specific effects, not arbitrary ability transplant. Prefer matched adapter/teacher baselines and target capacity controls. Older paper included explicitly because thread links it.
- [Evolutionary Optimization of Model Merging Recipes](https://arxiv.org/html/2403.13187v2), §3.1: optimize weight-space mixtures and layer traversal via CMA-ES. Japanese math MGSM-JA: best parent 30.0, optimized 7B weight merge 52.0, combined 10B merge 55.2; generic Japanese scores 70.5 and 66.2 respectively. Search used 1,000 trials for weight-space optimization, 100 generations × population 128 for data-flow search; holdout separately described. Not free compute or an across-domain dominance claim.
- [Qwen3.8 Flash Reasoning One Spark](https://huggingface.co/elisepaul/Qwen3.8-Flash-Reasoning-NVFP4-One-Spark): community card describes dimensional folding/projection, scaling and grafting 64 DeepSeek experts. Norm calibration plus generated examples are not objective benchmark evidence. Reported 71.59 GiB model loading on DGX Spark; not small-model hardware. License metadata is other, check all upstream terms. Defer.
- [Character from Constitutions](https://github.com/wassname/character-constitutions): train deltas in base model, graft onto instruct, supplement chat adaptation; repo publishes rank-64 LoRAs and compares prompted and trained variants. Held-out passages and dilemma scorer distinguish tone, values and reasoning, but text overlap exclusion alone doesn't certify safe behavior or exact adherence. Relevant as benign behavioral adaptation with independently assessed retention and policy invariants, not an authority mechanism. No changes to safeguards.

## Pinned Hugging Face metadata

Observed 2026-12-28 via connector; Apache-2.0 model tags except One Spark (other). A card tag is not a complete legal or provenance review.

| Artifact | Revision |
|---|---|
| ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF | `8b0c21abbd86a247864dfe7053506a0cd05441bb` |
| caveman-so/caveling-2-mini-GSQ-RCO-GGUF | `d1621548225e7fd32680500ac15d0c9b153a2658` |
| rlkit/trinkling-order | `dd3216b4c659f6117fa48dbf4c1f653b0b746ce8` |
| rlkit/orderagent-sft | `a788d92d49d05b2aa614809b9ceb688be70aa285` (no license returned; do not train until verified) |
| Akahsizrr/fuse-1-Lite | `430c959e47556ae53fed18a9d97f7cf30876e6ff` |
| elisepaul/Qwen3.8-Flash-Reasoning-NVFP4-One-Spark | `cbea7fb70290a3c2c8283ce414022c99f459c00a` |

## Integration and next gate

First compare **stopping adaptation × quantization** as independent interventions in a pre-registered 2×2 experiment on actual text/tool tasks: stock vs Caveling, same quantizer tier where possible. Include existing IQ1_S and Dory small baseline, measure cold boot, peak process RAM, strict finished answers, independently checked task correctness, total tokens and CPU seconds per accepted outcome. Equal context/effort/maximum outputs; report truncated and invalid calls; no inference from model-card aggregate. Current cloud RAM (~10 GB) may not accommodate 9 GB weights plus runtime, so preflight only and hold if no safe headroom. Add selective routing/skill scaffolding separately via [Project 90](project-90-review.md); stronger models may teach verified tool trajectories, not serve as the source of transaction authority. The end goal is a replaceable portfolio of capabilities, with an exact world-state and permission boundary outside the models. No new GPU rental or power measurements.
