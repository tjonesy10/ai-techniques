# Decision models: first evidence review (2026-12-25 UTC)

Three primary preprints reviewed through alphaXiv selected PDF pages and code lookup; original repositories inspected. None of the following results is reproduced by this lab.

| Study | Useful finding | Caveat |
|---|---|---|
| [JevAgent v2](https://arxiv.org/abs/2612.26255v2), Tables 1–3 | Same-trained-backbone decision readout +2.06 text / +2.68 vision index points over generative counterpart; AndroidWorld RL 82.76% vs SFT 69.83%. | 27B on A800, task-trained candidates, free-form arguments use another model, no general long-horizon claim. |
| [LDM v1](https://arxiv.org/abs/2610.15501v1), Tables 3–4 | 40.6ms vs 7.38s median on two H100s, 44.2 vs 0.787 req/s. Dev confidence routing recovers median 92% of accuracy gap. | Readout timing excludes routing; token accounting excludes repeat prefill; test routing post hoc; source repo is placeholder. |
| [Decision Models Are Fast but Lenient Judges v1](https://arxiv.org/abs/2612.12159v1), Tables 2, 3, 5, 6 | Jev 93.6% choice accuracy but 46.1% wrong-answer rejection; on 97 commonly solved questions 63.4% vs reasoning model 93.7%. | Base/prompt differences; binary-choice guesses; confidence threshold can improve some open model results, not independent verification. |

## Feasible next candidate

[Kev-0.8B model card at pinned revision](https://github.com/jaredpalmer/kev/blob/80a7055f48664d626b9a9943ddda24f0f94a72f8/docs/model-cards/kev-0.8b.md) documents a Qwen3.5-0.8B-Base hybrid backbone with 11.3M LoRA parameters plus pointer head; code/adapter/base Apache-2.0 per card. Author reports 58.6% on breadth-v1 test (3,089 questions), 69.7% on transfer-v4 locked test (656), 27.4% coverage at <=5% error on that latter suite, and explicitly warns that When2Call tool-routing accuracy is below chance. This is a candidate rather than a reliable router. BANKING77 appeared in adapter training; do not present prior X26 on BANKING77 as uncontaminated evaluation. README advertises CPU selection, but CPU readiness has now passed on a cloud host: pinned dependencies, verified 1.75 GB base and 43 MB adapter, two finite normalized responses (not a quality benchmark); see [readiness run](../runs/kev-readiness-001/README.md). Do not install remote code unreviewed, use paid endpoint, or download 27B model just to replicate results. Next freeze a fresh controlled evaluation comparing the actual Kev checkpoint with simple decision alternatives and independent verification.

JevAgent's [pinned source](https://github.com/taoszhang/JevAgent/tree/5ac044a95714f80d27ab800a078acf138991c468) has inference, Crafter and offline AndroidControl examples; online AndroidWorld and RL trainer are absent. Weight/data license is author-described CC BY-NC 4.0, separate from Apache-2.0 code. [LDM source](https://github.com/JianhuiWei7/LDM/tree/7d4696a0c53f60c64986849dbd5d6d3a12dd3914) currently offers README only.

## Architecture implication and next work

Separate proposing or ordering a candidate from validating it. A cheap decision model may choose a specialist, rank actions, or decide how much reasoning to buy, but exact evidence/current-state checks remain authoritative; don't turn confidence into permission. Compare decision model to a calibrated sparse specialist and a matched-base generative model (when feasible) rather than an unnecessarily large reasoning baseline. Include option permutations, none-of-the-above, stale or unsupported actions, and cases where a direct deterministic route wins. Use fresh formal-state/plan tasks independent of named training corpora. Verify fresh CPU runtime and freeze an actual evaluation protocol before measuring. No power measurement.
