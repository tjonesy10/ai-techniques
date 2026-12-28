# Frontier SFT: concentrate learning on verified, underrepresented decisions

Reviewed December 28, 2026 UTC. Maintainer-supplied [Shuyao Xu, Frontier SFT Recipe](https://timxsy.com/blog/frontier-sft/) (December 9, updated December 28), with primary [CDUP paper v1](https://arxiv.org/abs/2612.38896v1) (December 23).

## Recipe as hypotheses, not a universal prescription

Build the training distribution using realistic requests, reverse-generated requests from independently validated deliverables, and tightly specified tasks with executable acceptance criteria. Vary schemas, wording, and harnesses within each domain. Choose the extra generation effort according to current competence: strong-teacher traces, selective retention of independently successful student rollouts, minimal hints that can be removed without changing available evidence, or final artifacts from externally orchestrated pipelines rather than fabricated single-model trajectories. The blog's SVG demonstrations illustrate selection yield and hidden-hint leakage, not measured improvement in trained models; a suggested 30/70 realistic/designed mixture is a hypothesis. Avoid assuming that a polished trace is correct or that a stronger teacher needs no verification. The frontier token budgets are not appropriate for this lab.

## Primary evidence: CDUP

The paper relabels previously collected states with a self-teacher conditioned on distilled experience. A separate model proposes observable stages and a classifier; the first stage reached by fewer than 10% of episodes is the main experiment's bottleneck. Shift training passes toward that stage and later ones (8× relative repeat rate), keeping overall state passes and optimizer updates fixed, with at least one exposure to all retained states. No environment interaction is needed during training; environment access remains necessary for evaluation.

| Benchmark / model | Uniform context distillation | CDUP | Teacher with experience |
|---|---:|---:|---:|
| WebShop Llama-3.2-3B | 2.3% | 18.8% | 40.4% |
| WebShop Qwen2.5-3B | 7.8% | 10.9% | 21.9% |
| ScienceWorld Llama-3.2-3B | 21.4% | 38.3% | 56.3% |
| ScienceWorld Qwen2.5-3B | 15.4% | 25.3% | 45.8% |

Author-reported exact success, Table 2 and Appendix E.2: 384 evaluation episodes per cell from 128 held-out sessions/variations repeated three times. Figure 2's caption describes 240 ScienceWorld find episodes, a different breakdown. On Qwen/WebShop the headline exact success difference is not statistically significant (paired p=.155); over five seeds, 9.4%→10.1% success, but mean task score 23.6%→38.8%. The matched random-state repetition control stays within two percentage points of uniform exact success for all four settings. A different WebShop prompt improves 18.5%→31.8%, but changes the reach threshold to 50% and recollects data; not zero-shot harness transfer. ALFWorld was not upsampled because uniform distillation already approached the teacher. The paper also reports larger 7B/8B gains. Llama WebShop has 3,176 retained teacher responses, 6,352 total passes and 100 updates; other settings use different data sizes. This is full-model training, not LoRA. The authors used a stronger external model for experience and stage extraction; teacher labels need not have executed successfully. Fixed update count is not necessarily equal token count, CPU/GPU time or energy. No independent reproduction or raw deployment data audit.

## Lab direction: learning from the runtime's own evidence

The verified runtime exposes precisely the state transitions a model should learn from without gaining authority to execute. Use benign synthetic document/structured-data/code tasks and the exact independent acceptance engine. Export only original or explicitly licensed, non-sensitive records: task family and split, visible observation IDs, schema/version, stage, proposed typed action, independently checked disposition, and exact result receipt. Separate inaccessible teacher hints and reference answers from the student prompt; reject unsupported assertions, unexecuted outcome claims, hidden-answer shortcuts and falsely stitched trajectories. Failed attempts are useful for training a correction or abstention, not as demonstrations of completion.

Proposed bounded experiment (not registered or run):

1. Use the existing frozen small model or compact action classifier, with a competent independently checked teacher and unchanged gate. Freeze train/test task families, paraphrases, unseen schema/harness and composed cross-domain test splits before learning.
2. Compare uniform supervised action labels, equal-pass random upsampling, reach-based upsampling (derive reach from typed state, not a model's self-report), and balanced coverage of underrepresented but legitimate branches. Keep all observed stages represented; a truly unseen stage cannot be recovered by repetition alone.
3. Separately compare realistic-only vs mixed designed and reverse-generated requests, and light hints vs no hints with independent leak checks. Keep the exact same student-visible evidence at evaluation. Do not train on evaluation templates or hidden answers. Preserve final delivery separately from intermediate step quality.
4. Test whether gains persist across action/schema names, new families and mixed skill sequences; include authorization failures, missing prerequisites, stale revisions, and valid exceptions. Measure independent end-to-end accepted task count, wrong actions, abstention, per-stage progress, forgetting, unique examples, total tokens, CPU/GPU time, training/teacher/judge costs and cost per verified outcome. Compare against exact rules, retrieval and fixed-weight context reuse at equal total budgets.
5. Start with the cheap action-level analogue, then preregister a small actual SFT/LoRA test if hardware and checkpoint permit. Do not call action-label training token-level context distillation or claim a general model improvement.

See [tiny model improvement](tiny-model-improvement.md), [verified runtime specification](verified-compound-ai-spec.md), and [efficiency](efficiency-cost.md). Prior X106–X108 results argue for competent teachers and cheap baselines first. M2–M4 runtime remains critical path.
