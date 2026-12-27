# Probabilistic decisions and composition: primary-source review

December 27, 2026. Seven primary preprints reviewed through alphaXiv discovery and frozen arXiv PDFs. Corpus records carry versions and PDF hashes; all numerical claims below are author-reported, not lab replications.

| Paper | Measured finding | Implication and boundary |
|---|---|---|
| [ProbabilityBench](https://arxiv.org/abs/2610.17016v1), Table 2 | Exact Bayes error on synthetic peer-review memos rises from .034 to .091 to .109 as novelty and then validity are hidden. | Compare forecasts with an exact distribution, not just sampled labels; this is a synthetic peer-review generator, not a model of actual publication decisions. |
| [Diagnosing and Improving Probabilistic Reasoning](https://arxiv.org/abs/2609.38005v4), Table 2 | Weather belief-only training reduced belief regret by .125 but increased optimization regret by .101 in independent calls. | Separate beliefs, utilities and actions; interface format affects gains. |
| [JevBench](https://arxiv.org/abs/2611.31533v1), abstract and leaderboard | Uniform input-ignoring predictor scores 89.4 coherence at 39.8% accuracy; mini/full ranking correlation .983. | Coherence is not correctness; test both. Synthetic cases and fixed tolerance. |
| [RELOAD](https://arxiv.org/abs/2611.07736v1), Table 1 | Von 395M longer-chain accuracy 70.6% single-pass, 85.4% adaptive, 85.7% four-pass; layer applications 28/53/55. | Jointly train looping and stopping; not evidence for adding loops to an arbitrary frozen model. |
| [DecideSQL](https://arxiv.org/abs/2612.00962v1), Table 2 | Vehicle query answer error .412 for data labels vs .084 for text labels with the 26B decision engine. | Explicit truth reference is essential. Calibration uses 200 labels/predicate, not unlabelled deployment. |
| [Do Frontier Model Ingredients Add Up?](https://arxiv.org/abs/2611.24540v1), Table 2 | 16 architectures × 2 seeds, ~51.5M active parameters. Expert and Muon contrasts -.0983 and -.0506 nats. | Screen architecture combinations with factorial designs and matched seeds. Aliased effects and variable total capacity constrain causality; no serving cost or downstream output evaluation. |
| [StartLux-Decision](https://arxiv.org/abs/2610.17309v2), RLCD2 ablation | 4B termination 89.5% to 99.3%, mean trace 1,140 to 722 tokens, accuracy 74.35% to 74.82%. | Termination and cost are separate endpoints; all cases in this comparison deliberate, so it does not establish selective routing gains. |

## Lab direction

1. Verify exact posterior inference on ProbabilityBench's benign synthetic peer-review world using an independent enumerator. Quantify when a cheap evidence query justifies its cost under declared asymmetric utilities.
2. Test the existing Dory and Inkling checkpoints as frozen belief estimators, retaining raw choice logits, probabilities after explicit normalization, label-order controls and an exact policy comparator. Compare sampled-label accuracy, squared probability error and decision regret, not just one metric.
3. Test robustness of probability calibration and complement consistency on a separate benchmark. Keep model agreement and coherence separate from correctness.
4. For architectural combinations, start with a small factorial screening design. Hold active compute and data fixed, report total capacity, and verify interactions before investing in a larger architecture.

No new model inference, training, power metering or spending is claimed by this literature review.
