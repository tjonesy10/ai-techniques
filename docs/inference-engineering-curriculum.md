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
