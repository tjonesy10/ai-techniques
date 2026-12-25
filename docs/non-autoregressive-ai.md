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
