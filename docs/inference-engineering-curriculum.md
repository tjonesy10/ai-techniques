# Inference engineering curriculum and lab map

Maintainer supplied [Inference Engineering, from Scratch](https://ai-inference-engineering-from-scrat.vercel.app/) and its [source repository](https://github.com/ItWasYou-SAM/AI-INFERENCE-ENGINEERING-FROM-SCRATCH). The [pinned roadmap](https://github.com/ItWasYou-SAM/AI-INFERENCE-ENGINEERING-FROM-SCRATCH/blob/f0df03c5089eea62184cc6b55fe7a692f2bc643a/ROADMAP.md) records 126 chapters in 18 modules, four levels; repo declares MIT. Reviewed 2026-12-26. This is an educational resource and pointer to implementations, not comparative research evidence. No upstream code executed.

## High-priority lab sequence for our text-first research

| Curriculum section | Lab use in ai-techniques | Evidence to collect |
|---|---|---|
| 1.6, 3.3–3.5 | Small CPU reference forward pass and roofline model | Weight reads, FLOPs per output, batch, context, independently checked logits |
| 9.1–9.3, 9.6–9.10 | Account for full cache footprint, paged allocation, compression, offload, recurrent/hybrid alternatives | Payload versus physical allocation, page overhead, exact/approximate quality, long-context changed-query cases |
| 10.1–10.4, 10.8–10.10 | Model batching, admission, prefix reuse, fairness | TTFT, inter-token latency, p95/p99 completion, accepted jobs/s, starvation/eviction sweeps |
| Module 11 | Speculative decoding, sampling, constraints | Target agreement, draft acceptance, fallback, distribution checks, complete-task outcome |
| Module 12 | Weight/activation/KV precision and kernel support | Packed file bytes, resident memory, quality by task, prefill/decode time by platform |
| Module 13 | Honest benchmark methodology | Cold/warm conditions, seed/sample counts, SLO goodput, failures and retries |
| Modules 15–16 | Routing and economics (after local baselines) | Cache affinity, migration/transfer costs, fault recovery, resource per accepted task |

Start with CPU-labelled labs (not a new GPU dependency), and inspect/pin individual lab source before adapting or running it. Reuse existing research fixtures and exact verification instead of counting completion of a tutorial as an experiment. GPU examples remain design leads until suitable authorized hardware exists. 

## Ingestion rule

Use the course's [sources index](https://ai-inference-engineering-from-scrat.vercel.app/sources) to discover original papers and software. Review them separately, pin versions and distinguish educational illustrations, theoretical bounds, and author-reported measurements. Some cited material is explicitly a placeholder; skip such entries until the actual source is available.

Apply the course's cost arithmetic as a *baseline prediction*, not a measured throughput claim: for uniform GQA full context, ideal KV payload = 2 × attention-layer count × KV-head count × head dimension × context tokens × bytes/element (then multiply by independent sequences). Quantization metadata, page slack, sharing, sliding windows, recurrence, scratch space, and runtime allocations change this bound. Likewise ideal bandwidth-limited decode steps/s = sustained bytes/s divided by bytes read per step; actual sustained bandwidth, active model weights, cache reads, batching and synchronization must be measured. Evaluate our existing Inkling/Dory and KV candidates using whole-task criteria, not just these idealizations.

Related local plans: [KV research resources](kv-cache-research-resources.md), [HorizonKV](horizonkv-review.md), [Neutrino-2](neutrino2-review.md). The lab's power measurement deferral remains in effect.

### Kernel Design Agents (KDA)

[Zou et al., KDA v1](https://arxiv.org/abs/2612.38337v1), [author code/workflows/skills](https://github.com/NVlabs/kda), §§3–4. Engine profile -> self-contained executable contract (reference, representative workload, layout bounds, per-output tolerances) -> isolated candidate worker -> independent judge -> real-weight end-to-end integration with off-by-default flag and rollback plan. CPU-only coding worker submits development jobs to shared GPU scheduler; candidate-only submissions to frozen judge; smoke/public stress feedback detailed, hidden holdout pass/fail only, isolated timing reruns live baseline on same device, perturbed input buffers validate replay. Early synthetic shortcut example 3.74× apparent -> 2.48× valid after correction. Agent persistence via fresh sessions and disk artifacts, not ever-growing conversation. Concise measured hardware/profiling skills outperform broad manual dumps in tested tasks.

Source-reported 16-kernel 4×GB300 campaign: 24.9% fewer output tokens and 76.5% fewer uncached input tokens vs directly launched subagents; five attention tasks Ralph Loop geometric mean speedup +13.9% vs native goal loops; skill ablation best-per-task speedup +13.5% across five models/four tasks. End-to-end SGLang mean TPOT speedup 1.13–1.42× B300 clusters, 1.08–1.17× Qwen4-35B-A3B RTX 5090; 4.42× competition throughput result on 8×H200 816B MoE is distinct. Reported 53 upstream merged PRs, not independently counted. These are hardware-specific, source-reported comparisons; do not transfer to CPU or 20W without measured workload. Search cost, GPU access and engineer time must be counted when calculating payback.

Lab adaptation: CPU-first candidate optimization on one pinned text inference operator (e.g., exact output projection or memory index). Freeze externally owned correctness judge, including real varied distribution, dtype/shape edge cases and changed input, then time on the same threads/hardware. Reject constant/cached outputs, incorrect numerical tolerance and hidden work; compare strongest stock operator, optimized candidate and simple baseline. Integrate only after real model end-to-end readout and cost checks. Compare fresh vs persistent-session search on separate development tasks; keep held-out cases inaccessible and cap attempts to limit adaptive overfit. GPU experiments deferred until authorized hardware is available. No paid compute.

## December 31 update: Inside vLLM track

[Upstream merge b607471](https://github.com/ItWasYou-SAM/AI-INFERENCE-ENGINEERING-FROM-SCRATCH/commit/b60747194c932c1c95d688875a9b3ac6e172dc8a) opens [Inside vLLM](https://ai-inference-engineering-from-scrat.vercel.app/vllm). The pinned README/roadmap now report 141 chapters, 19 modules, 94 lab chapters (47 CPU-capable), versus the earlier 126/18/80/33. The main course landing page still displayed the older 126 total when reviewed. New track reconstructs ten components from block hashing through scheduling, four historical bug fixes and a contribution stage, with comparison against real vLLM tests. It specifies Linux, roughly 3.5 GB for CPU vLLM setup and 6 GB free disk. No installation, execution or claim of deployment. The lab should adapt the technique of reference-trace comparison and historical regression cases for the Rust verified cache/admission runtime, with independent invariants and adversarial tests beyond upstream fixtures. Do not copy source or assume the tests prove correctness.
