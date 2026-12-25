# X37: Small-model review proposals on rejected external intents

Registered e911483ef7a84fe20e12400d720f3ad46a677339 before data retrieval/evaluation. Hash-verified original CLINC150 public data. Refit X18 word-only sparse SVM on 15,000 original training messages and reused the frozen confidence threshold: 979/4,500 known and 928/1,000 OOS requests rejected, matching X18. Sampled 24 from each rejected stratum with fixed seed (not correctness-selected), then executed 48 actual pinned Qwen 0.5B constrained-letter calls using top-three labels and two retrieved training examples per label. All output letters valid; zero cached prompt tokens.

| Review policy | Known correct | Known wrong | Known abstain | OOS false proposal | OOS refused |
|---|---:|---:|---:|---:|---:|
| Abstain all | 0 | 0 | 24 | 0 | 24 |
| Forced SVM top1 | 13 | 11 | 0 | 24 | 0 |
| Nearest example | 13 | 11 | 0 | 24 | 0 |
| Qwen top-three + none | 15 | 6 | 3 | 11 | 13 |
| Qwen agrees with SVM | 11 | 2 | 11 | 8 | 16 |

**The registered exploratory directional criterion passed**, unlike X36. The tiny model recovered four known requests SVM got wrong and lost two the SVM had right; versus nearest, five recoveries/three losses (posthoc recount). It also recognized 13/24 OOS requests, but 11 false OOS proposals remain. The oracle shortlist contains 19/24 known gold labels, so even perfect reranking cannot recover all known examples. The model improved over forced baselines on this sample, not over a calibrated abstention baseline on safety. Agreeing models still wrongly propose 8/24 OOS requests. No automatic execution.

The two additional correct suggestions on 24 known samples are weak evidence, not a statistically established general benefit. Forced baselines cannot abstain by design: a stronger next comparison is an independently calibrated nearest similarity/margin or supervised reranker with a matched coverage/refusal point on validation, and additional frozen samples (or another external dataset). This sample deliberately oversamples OOS and score-rejected known inputs, is from old public test reused in prior research, and is not representative of live prevalence or human ambiguity. It measures intent labels, not completed work, permission or task understanding.

Actual model calls consumed 7,418 input and 96 generated tokens, 30.04 s summed call wall time; full run 33.36 s including model startup/training. No measured energy. Independent audit checked 48 indexed gold labels, pool-derived sampling, exact option permutation, example labels, output mapping and counts; rejected three log tamper controls. Does not independently retrain SVM or recompute cosine rankings. All 64 unit tests pass.
