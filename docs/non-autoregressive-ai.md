# Non-autoregressive AI and alternative generation

Maintainer priority, 2026-12-24 CT. Linked questions Q01, Q02, Q04, Q05, Q06, Q08, Q11. Investigate approaches that do not require left-to-right token generation, including masked discrete diffusion, continuous diffusion, parallel prediction, iterative refinement, energy-based/constraint models, encoder-only predictors and hybrid block/AR-diffusion approaches. Non-autoregressive does not imply one forward pass or constant latency.

## Research questions

- What are the tradeoffs among parallel predictions, denoising/refinement steps, output length, actual throughput and latency on a modest CPU/accelerator? Compare end-to-end compute, not claimed tokens/second alone.
- Can global editing, bidirectional context or iterative constraint satisfaction improve reasoning, planning and creative candidate diversity? Does global context improve correction without corrupting already verified portions?
- Compare equal-quality and matched-budget non-autoregressive, autoregressive, looped and hybrid alternatives. Include direct structured prediction when a long text output is unnecessary; compare deterministic solver where formal constraints suffice.
- How do partial outputs, intermediate confidence, invalid structured outputs, streaming and long-context memory affect usefulness? Test early stopping and independently verified partial completion.
- Explore a looped diffusion backbone, shared latent refinement, decision model controlling masks/steps or selecting denoised candidates, and a conventional AR fallback. Do not assume these compose without compatible interfaces, runtime and training.

## Initial alphaXiv screening queue

D-20261225-05; titles only, pending primary methods and artifact reviews:
- [DiffResearch: Accelerating Deep Research with Diffusion Language Models](https://arxiv.org/abs/2610.28909)
- [Beyond the Sequentiality Bottleneck: A Hybrid Diffusion-Autoregressive Framework for Efficient Multimodal Reasoning](https://arxiv.org/abs/2610.28584)
- [Set Diffusion: Interpolating Token Orderings Between Autoregression and Diffusion for Fast and Flexible Decoding](https://arxiv.org/abs/2607.01775)
- [Reasoning with Latent Tokens in Diffusion Language Models](https://arxiv.org/abs/2602.03769)
- [Don't Restart the Loop: Carrying State in Looped Diffusion Language Models](https://arxiv.org/abs/2612.24815)
- [A Diagnostic Study of Faithfulness in Diffusion Language Models for Table-to-Text Generation](https://arxiv.org/abs/2610.29602)
- [Discrete Diffusion in Large Language and Multimodal Models: A Survey](https://arxiv.org/abs/2506.13759)

## Candidate experiments (not executed)

1. Find a runnable open small checkpoint or bounded structured-prediction baseline. Confirm training/inference semantics, license, RAM and hardware kernel support. Avoid treating speculative AR decoding as intrinsically non-autoregressive.
2. Freeze exact structured reasoning/composition tasks plus held-out transfer and compare matched prior/conditioning, output length and wall time. Score verified correctness, feasible novel candidates, errors, latency and peak RAM; inspect denoising steps and per-step compute. Report weaker or null results.
3. Compare fixed refinement with validation-calibrated adaptive stop and verification-based early release; include false-confidence and late-step corruption controls. Test a hybrid proposal → decision scoring → exact verifier pipeline against direct solver and best single model.

No measured watts until X01 resumes.

## CDLM-Solver: stronger feedback at fixed weights (2026-12-24)

[Primary paper, v1](https://arxiv.org/abs/2612.41338v1) · [Author implementation](https://github.com/polyadic-research/cdlm_solver). Author-reported, not a lab reproduction.

The method modifies the sampler, not the trained model: extrapolate successive token-distribution predictions to improve consistency across positions, concentrate calls where neighboring positions affect each other, discount fixed starting-noise bias, and apply a composition projection to limit copying. Works with both learned-embedding LangFlow and one-hot FLM. No extra network call per step.

| Model / data | Native 1024 NFE Gen-PPL | Solver 16 NFE Gen-PPL | Native → solver entropy |
|---|---:|---:|---:|
| LangFlow LM1B | 73.0 | 31.6 | 4.30 → 4.39 |
| LangFlow OpenWebText | 38.6 | 18.8 | 5.29 → 5.58 |
| FLM LM1B | 89.8 | 59.9 | 4.30 → 4.37 |
| FLM OpenWebText | 61.5 | 35.8 | 5.34 → 5.21 |

On 1024-token OWT batches of 32 on one H200, compiled native LangFlow took 92.9 s and the compiled 16-NFE sampler about 2.1 s (~45× from unrounded timing); comparable AR models took 2.3–2.7 s. Against the 162M OWT AR at top-p 0.95, consistent forced-choice preference was 67:64 in 192 paired comparisons, not significant. Do not translate 16 full-sequence evaluations into 16 AR token evaluations or claim a 45× advantage over autoregression. At 32 NFEs the 171M diffusion model was not clearly preferred to GPT-2 medium. The paper reports largely local fluency rather than better document coherence, greater between-sample phrase overlap, and scorer-dependent rankings; removing composition projection collapsed entropy while improving perplexity. Internal B's 32-NFE perplexity actually exceeded native 1024-NFE (18.4 vs 16.5).

**Next experiment:** after verifying checkpoint, runtime, license, and disk/RAM requirements, compare native and CDLM-Solver with fixed seeds, 8/16/32/128 NFEs, plus same-length matched-size AR at batch 1 and feasible higher batches. Score text correctness on conditioned structured completion separately from unconditional fluency; track valid outputs, exact constraints, independent rubric, diversity across seeds, CPU/wall time, peak RAM, and compilation overhead. Establish a cheap deterministic baseline for exact constraints. Start with existing checkpoint rather than training; no paid GPU or power measurements. No evidence yet that the sampler transfers to Dory/Inkling or improves long-horizon reasoning.

## Nipux Blitz-1: hosted block diffusion (2026-12-30)

[Vendor announcement, December 28](https://www.nipux.com/blog/blitz-1) · [API documentation](https://app.nipux.com/docs) · [Vendor homepage](https://www.nipux.com/). Maintainer-shared lead; reviewed December 30, not independently benchmarked.

Nipux reports converting an unspecified Qwen checkpoint to blockwise diffusion, iteratively retaining or revising predicted positions. Predictable outputs require fewer passes. The launch reports about 700 tokens/s; the homepage's separate comparison reports 433 tokens/s for Blitz-1. Neither is a matched, independently measured local runtime. Published xhigh scores include Terminal-Bench 2.1 (68.3%), LiveCodeBench (80.5%), GPQA Diamond (87.1%) and SWE-Bench Pro V2 (97.7%). The comparator scores come from other evaluations, not a common controlled run. Base revision, parameter count, conversion recipe, hardware, per-request refinement costs and independently reproducible weights are not established by the announcement. Do not interpret API throughput as evidence of 20 W operation or a small checkpoint.

The documented endpoint is OpenAI-compatible, model `blitz-1`, with tool calls and structured output; conversation state is client-owned. Listed rates are $0.10/M input and $0.50/M output tokens. The provider advertises $5 starting credit, not an authorization to create accounts or use paid services.

**Decision:** retain Blitz-1 as a hosted candidate for fast parallel draft generation or sequential agent stages, not decision authority. If authorized later, qualify against the same exact text/code tasks, fixed inputs, effort and output limits, with independent acceptance, p50/p95 full-task time (including network, retries, verification and tool execution), billed reasoning/output tokens, validity and cost per accepted outcome. Compare direct deterministic specialists and strong AR baselines; stratify predictable versus difficult output and count cancellations and holds. Test read-only public fixtures, never private records or credentials. A fast but incompetent backend must fail admission, as the Dory reference experiment did. For local reproduction, pursue the open CDLM-Solver lineage above; do not assume Blitz-1's weights or training recipe are available. No API calls or experiments conducted.
