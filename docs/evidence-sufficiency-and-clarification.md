# Evidence sufficiency and selective clarification: three reviewed sources

These sources inform the next experiment, not proof that its cheap model will be safe. Read through alphaXiv PDF queries at the pinned arXiv versions; distinguish author-reported results from our local work.

## NEI is not a single construction

Qiu, Han & Huang, [Evidence Absence Is Not Evidence Insufficiency](https://arxiv.org/abs/2605.26663v2), §§3–6 and external controls Table 33/34. The authors distinguish placeholder/empty evidence, unrelated evidence, high-overlap retrieval misses, and same-document/rationale insufficiency. Their placeholder-trained DeBERTa reached NEI-F1 1.000 on its matched placeholders but 0 on BM25 near-misses and cited non-rationales (five seeds); other encoders also failed. The FEVER subset control's placeholder-trained TF-IDF likewise had 1.000/0.000 placeholder/BM25 NEI-F1. HoVer missing-hop candidate control had 0.000 NEI-F1 and 0.431 false-support rate under placeholder training, compared to 0.835 NEI-F1 with matched missing-hop training; HoVer candidates not human-validated. The same-document subset remains constructionally distinct, not universal artifact-free hard NEI. These are author results, not reproduced.

**Local decision:** source availability and semantic support are distinct states. Do not call a missing artifact "NEI" as if a relevant source had been read. Evaluate real related insufficiency paired with the same claim and separate standalone insufficiency. Record source construction and held/missing conditions separately.

## Clarification value is not just confidence

Dong et al., [Stop or Clarify? Experience-Conditioned Active Fact Verification](https://arxiv.org/abs/2610.34941v1), §§4–6 and Appendix B. SEAC combines stop risk, a trajectory-conditioned estimate of observed clarification utility, and action cost around a fixed verifier. It reports accuracy gains over strongest baselines of 4.6/2.1/3.1 percentage points on SciFact/LIAR/FEVER; paired significance on LIAR/FEVER but not SciFact (Holm corrected p=.174). Equal-budget diagnostics hold action budgets rather than assuming added retrieval is free. Proxy is observed quality/risk change, not counterfactual causal utility; SciFact dev 300, LIAR label adapter and FEVER dev; two 4090D GPUs. Not directly comparable to local CPU or human-review performance.

**Local decision:** prioritize clarification if the missing *specific source or evidence* could resolve the task, not simply because confidence is low. Measure accepted work, correct holds, wrong releases and review resource budget. Future controlled test should compare targeted review with random and uncertainty-only at fixed budget, preserving source revision authority.

## Class distribution can reverse a model ranking

Le, Nguyen & Le, [When Accuracy Misleads](https://arxiv.org/abs/2612.35199v1), Table I and distribution sensitivity analyses. On AVeriTeC dev with 57.6% refuted, authors report frozen Qwen3-8B historical-error prompting 54.91% raw accuracy vs neutral 46.18%, but balanced accuracy 42.10 vs 42.17; header-only 44.76 balanced accuracy. Five exemplar seeds and reweighting showed gains shrink near uniform priors and reverse under indeterminate-heavy priors. Prompt artifacts and benchmark-specific four-class labels limit generalization.

**Local decision:** report class-conditioned recall/precision and macro-F1; stress accepted-risk/coverage under label prior shifts, not only overall balanced test accuracy. Post-hoc prior weighting is a sensitivity analysis, not a new measured deployment distribution.

See also [X125](../runs/X125-heldout-001/README.md) and [X126](../runs/X126-heldout-001/README.md): exact source revisions and efficient semantic model ranking did not yield a dependable automatic release gate.
