# Compiler-aware inference, conditional cache verification and latent handoff

Four primary PDF reviews from 2026-12-27, source-reported only. Distinguish exact inference semantics, probabilistic approximation, and downstream task acceptance; none grants authority to act.

## MORTIS: Compiler-Guided KV-Cache Management for LLM Agent Programs

[Primary source](https://arxiv.org/abs/2611.08638v1), §4.1–4.5; Figures 5–7; Table 2.

**Reported:** Geometric mean JCT speedup 1.45× and prompt-token throughput 1.49× over SGLang; maxima 1.99× and 1.97×. Coding accuracy 55.3% original vs 54.8% MORTIS; fact-check 16.3% vs 21.9%. Prefetch ablation at most 2.6% throughput reduction in mixed workload.

**Boundary:** Prompt reordering is not semantically or token-identical; task quality varies. Findings from one GPU/model under concurrent load; saturated load converges toward baseline; prompt tokens served are not accepted outcomes.

**Next experiment:** After the typed runtime is functional, annotate each input with exact identity, revision, audience, mutability and last use. Compare unchanged ordering/ordinary prefix caching with lifetime-aware re-layout under fixed answer checks and separate policy scopes. Retention is not authorization.

## Verify Before You Fetch: Reliable KV Cache Compression for LLM Inference

[Primary source](https://arxiv.org/abs/2611.11319v1), Theorem 2; §5.1; Figure 3; §5.4; Appendix A.3 and Table 4.

**Reported:** Qwen3-4B on 32K RULER at 32× GPU cache compression: dense 87.9, KVzip 5.2, VerKV KVzip-based with 2-bit sketch 86.3. H100 vLLM reported 1.6× decode throughput vs full offload at 86.7 vs 88.0 score and 47× lower host traffic.

**Boundary:** Theorem 2 covers fixed query, exact sketch, independent Poisson sampling and ordering/coefficients independent of samples; practical 2-bit sketch does not meet exact-sketch premise. Per-head denominator bound is not end-to-end correctness; long-context LOFT quality can fall substantially. Full host cache remains; no wall-energy result.

**Next experiment:** Reproduce numerical denominator coverage on saved small-model attention traces with independent held-out queries, compare exact, approximate and adversarially biased sketches, and count fetch bytes as well as false certificates. Never use these probabilistic certificates to authorize external effects.

## Universal Neuralese: Cross-Family KV-Cache Communication for Multi-Agent LLM Swarms

[Primary source](https://arxiv.org/abs/2612.08683v1), Abstract; Tables 2–3, 5; §4.4, §4.5 and §7.

**Reported:** Mixed swarm standard routing 93.39% vs English 94.16%, stripped 59.53% vs 69.65%. SmolLM2→Qwen 64-slot payload 1.75 MiB vs 358 B English; protocol-matched pure KV handoff 16.6–19.4× faster. Code generation pure KV 5/100, two-worker 6/100 vs English 28/100 and raw spec 53/100. 64 slots HotpotQA 46.5% vs summaries 85.5%.

**Boundary:** Handoff latency not full task latency; code receiver generation excluded from worker timing. Mixed swarm not separately timed; payload vastly larger than text, so network cost matters. Document-level likelihood scoring, joint multiple choice near chance; same-width mapping constraint. No significant broad synthesis gain over copied words.

**Next experiment:** Treat latent transfer as candidate routing only. Compare raw source, deterministic extracted entities, copied words and latent messages on independent tasks, include byte transfer and downstream correctness. Keep evidence exact or fetchable, never use latent state as a receipt.

## CODA: Efficient Long-Context LLM Serving via Lossless KV Cache Offloading

[Primary source](https://arxiv.org/abs/2612.22688v1), Abstract; §3.3–3.5; §4.1–4.3; Figure 12; §4.6.

**Reported:** Maximum throughput 1.30–2.79× baseline vLLM H100 and 2.16–3.44× GH200; 23–48% over VeriCache. H100 AA-LCR 33–112% over vLLM+Vegas maximum throughput. Loading only evicted KV saved 14–24% PCIe traffic vs VeriCache. Layer pipelining vs all-layer prefetch reduced buffer pressure (all-layer alternative 18.5% lower throughput average).

**Boundary:** Distribution preservation assumes correct full-target verification/sampling rather than arbitrary equivalence of floating point implementations. Reported throughput not accepted task results; AA-LCR cache warmed ≥99.3%, agent workloads use two GPUs. ~20 min per-model profiling and large host DRAM; GPU results not laptop evidence; authors say future open-source release.

**Next experiment:** Keep draft computation untrusted; only full target verification commits tokens. For CPU experiments separate speculative acceptance rate, bytes read and cold/startup cost before attempting host/offload; X78 showed simple CPU speculative decoding slower.

## Architecture implication

Use the typed workflow IR to expose value identity, audience and lifetimes, then optimize deterministic prefix caching as a separate compiler pass. Keep an exact reference path and score paired decision fidelity plus independently accepted outcomes. Conditional fetch can make approximate attention more trustworthy but does not certify task correctness. Speculative decoding can preserve the target distribution under its assumptions; do not confuse that with authorization or factual correctness. Latent communication is promising for routing, not an authoritative record. These remain backend options after the M1/M2 runtime work, not dependencies.
### FTLC: compile-time specialization, not a verified compiler (2027-01-01 UTC)

User-supplied [FTLC source at 7dbc80b (v0.5.11)](https://github.com/rysana-os/ftlc/tree/7dbc80beed41797a759c321a46f36f93f3bf7b3f), MIT with runtime exception and third-party notices. The [compiler README](https://github.com/rysana-os/ftlc/blob/7dbc80beed41797a759c321a46f36f93f3bf7b3f/readme.md) claims extensive differential testing against GCC/Clang, direct native generation and default optimization. Its [compile-time plugins](https://github.com/rysana-os/ftlc/blob/7dbc80beed41797a759c321a46f36f93f3bf7b3f/docs/plugins.md) are the most relevant design: schema/data imports become typed constants, regexes become compiled matchers, unit types reject dimensional mismatches, and layout annotations enforce size/cache-line constraints. They shift parsing and validation to build time, a useful analogy for small typed decision kernels and symbolic skills. This is not a proof of compiler correctness, nor a measured inference speedup.

The [documented compatibility limits](https://github.com/rysana-os/ftlc/blob/7dbc80beed41797a759c321a46f36f93f3bf7b3f/docs/differences.md) matter for ML: no linking prebuilt objects/libraries, no OpenMP, limited sanitizer coverage, experimental half precision, altered function-pointer representation and different numerical/ordering semantics. Native compiler plugins are executable code in the build trust boundary; never admit arbitrary generated plugins based on model self-review. No installation or execution performed. Keep Rust/Python as existing defaults; if a narrow comparison is warranted, freeze pure integer kernels and compare reference Rust/C++/FTLC against independent exact oracles, deliberate invalid schemas/layouts, reproducible build identities, compilation latency, executable size, and CPU per correct result. Use pinned, isolated tools; no runtime claims from source inspection alone.
