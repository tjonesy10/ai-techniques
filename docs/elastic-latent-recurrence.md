# Elastic latent recurrence: a small model with adjustable effort

Primary [ELR v1](https://arxiv.org/abs/2610.12582v1), reviewed via alphaXiv PDF and arXiv HTML on 2026-12-26. Maintainer supplied the paper. This is a trained architecture, not an inference switch that can be applied to an arbitrary frozen model. It directly tests whether small-model capability and cost can vary at a fixed weight footprint.

## Mechanisms and evidence

- Shared middle block: 14 input, 24 recurrent and 14 output layers in the hybrid 4B/30B-A3B experiments. Effective depth at 1/2/3/4 loops is 52/76/100/124 executed layers. State revision is gated by a learned token- and channel-dependent step; the training schedule mixes depths within updates with a subset always running one loop. Loop conditioning lets the shared weights distinguish the iteration and intended budget. Late mixed-depth training avoids repeatedly executing the block throughout the entire pretraining run.
- At matched data and parameter count (not matched training FLOPs), the 4B dense hybrid achieved 65.13 mean accuracy across ten tasks at one loop, against 65.65 for the non-recurrent baseline, and 72.38 with four loops. The 30B-A3B hybrid achieved 66.08 versus baseline 65.04 and 70.83 at four loops. Individual tasks differ: one-loop 4B trails GSM8K by 5.3 pp despite the near-equal average. Two loops account for 79% of the 4B's total gain from one to four. Source §4, Figure 2.
- Estimated extra layer-execution training cost for delayed mixing is 16%, not measured wall energy. In the distinct MoE training experiment, replaying first-pass expert routing cuts mixed-depth update time by 11.7%; expert computation and dispatch remain. This is not a general routing proof.
- On an H100, 4B fixed-length BF16 latency measurements (batch one, 1,024 prompt, 128 output tokens) found four-loop TTFT/decode latency 2.33×/2.06× the non-recurrent baseline. Koi-4B post-training reports estimated AA-Index v4.1 of 18 to 29 at one-to-four loops, using authors' evaluation, CritPt not run, no matched non-recurrent post-trained baseline. Shorter generation partly offsets additional per-token cost; it does not make deeper inference free.

## Cache policy: accuracy and completion diverge

Per-loop recurrent attention KV grows with loop count. Last-loop reuse overwrites entries at each iteration: earlier tokens contribute their final-loop states even to earlier-loop queries. It is a quality-changing approximation, not a lossless cache compression. It does not guarantee constant entire process memory or safe mixing of cache records with different loop budgets.

The Koi-4B paper's §5.3 and Appendix C.2 report mostly small accuracy losses in the selected tables, **but** omit GDPval from the comparison because incomplete tasks do not receive judgments and the judging reference sets differ. At four loops last-loop caching failed 52/220 tasks versus 12/220 for per-loop caching (mostly timeouts); at 2/3 loops failures were 13/29 versus 1/6. Agent turns rose 17–19%. An apparent quality gain on survivors can hide failure to finish. Treat deadlines, retries, failed tasks and full-task cost as first-class metrics, not optional diagnostics.

## Released related model and runtime

NVIDIA's December 22 Dory2.0-4B release explicitly uses ELR with a 14/24/14 GDP/attention hybrid layout and describes 7T pretraining tokens plus 50B context-extension tokens. It is a later related checkpoint, not established as byte-identical to Koi-4B or the paper's 1T-token backbone.

- [BF16 model card/revision](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16/tree/d6a003a0790b0bf3b9b03a3b3f9e452b4b50d5be), [GGUF revision](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-GGUF/tree/a08b6fd522cfca5b2a5d63cb075073da944125c9), [NVFP4 revision](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-NVFP4/tree/f022d0a377748caa0442ee6b008d2b7f1113a7d2). API metadata confirms public, ungated repos; model card declares OpenMDW 1.1. Review terms, files and actual license before execution. The GGUF listing is BF16, not an official 4-bit CPU checkpoint.
- Card reports AIME25 74.8→94.6 and SWE-bench Verified 47.1→65.5 between one and four loops; two loops have a lower modeled cost per solved task on 10 of 13 tests. This proxy combines decode throughput, output count and solve rate, not total measured system dollars, RAM or energy. Each setting uses one run. Last-loop mode retains the one-loop attention KV capacity versus 2.5× at four loops with per-loop mode.
- [vLLM support PR](https://github.com/vllm-project/vllm/pull/69214) and [llama.cpp support PR](https://github.com/ggml-org/llama.cpp/pull/32766) are linked by the card; pinned author fork [c7a2009584dce855eb7dece379010e89f1ceb521](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521) supports loop configuration in documented Mac/CUDA build. CPU runtime and quantized model support unvalidated. AlphaXiv reports no paper-specific implementation; this released model/runtime is a separate reproducibility lead. Same-checkpoint self-speculation drafts at shallow depth and verifies at greater depth; verify exact distribution and rollback before measuring acceleration. Card notes prefix entries are separated by loop count.

## Prioritized local test plan

1. Do not train Dory from scratch. A 4B BF16 weight set alone is about 8 GB, excluding state; current research environment has ~9.7 GiB RAM and ~4.9 GiB temporary filesystem. No weights downloaded or code installed. First verify compatible CPU runtime and a provenance/quality-checked smaller format or a suitable authorized machine.
2. Compare the same fixed checkpoint at 1/2/3/4 loops, identical tokenizer/context, seed, output ceiling and prompts; include our existing small-model simplification and exact symbolic baselines. Select routing on development tasks only. Hold out changed factual queries, code, and exact arithmetic; record one-to-four per-item outcome transitions and abstentions.
3. Compare same-quality per-loop vs last-loop, at matched context and batch, including long-context SCBench-style follow-ups, missed deadlines, stale/prefix cache invalidation and loop-count changes. Count complete CPU, RAM, TTFT, decode and accepted outcomes, not just successful generations. Validate same-loop prefix reuse against uncached reference before testing speculative decode.
4. Only then test a bounded policy starting with one or two loops and escalating on calibrated uncertainty or independently detectable validation failure. Compare fixed loops and matched-budget randomized escalation. Record all spent compute, including retries and failed attempts. Select on accepted results per whole-task time and memory; preserve hard safety/authority constraints. Power measurement deferred.

This track complements [TALA and cache sources](kv-cache-research-resources.md) and the [looped transformer track](looped-transformers.md). It is not proof of general intelligence, perfect memory or 20-watt operation.

## Local execution follow-up (December 26, 2026)

[Dory2.0 CPU smoke test](dory2-cpu-smoke.md): verified community Q4_K_M checkpoint loaded and decoded at one, two and four loops on Xeon CPU; 52/76/124 executed layers, ~3.05–3.10 GiB peak RSS. One prompt only, no claim of reasoning benefit. NVIDIA BF16 remains untested here.
