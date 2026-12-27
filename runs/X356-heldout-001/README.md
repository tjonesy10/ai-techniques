# X356: Typed specialists fail to improve probability estimates on fresh domains

[Frozen protocol](../../docs/typed-question-routing-protocol.md) · [Fit-only selection](fit-selection.json) · [Report](report.json) · [Audit](audit.json)

Four JevBench domains unused in X355, 40 fit and 40 held cases, 199 held known binary labels. Fit-only whole-case leave-one-out selection was committed before held scoring. No LLM or third-party code execution.

| Method | Correct | Brier | Log loss | Confident wrong/selected | Similarity comparisons | Word lookups |
|---|---:|---:|---:|---:|---:|---:|
| pooled | 91/199 | 0.2648 | 0.7233 | 0/0 | 0 | 0 |
| cross_key | 96/199 | 0.2790 | 0.7617 | 8/18 | 10551 | 0 |
| key_prior | 85/199 | 0.2983 | 0.8113 | 17/31 | 0 | 0 |
| same_key | 95/199 | 0.3074 | 0.8674 | 28/54 | 1130 | 0 |
| naive_bayes | 98/199 | 0.3903 | 2.4722 | 67/138 | 0 | 18684 |
| selector | 103/199 | 0.2656 | 0.7320 | 7/17 | 7437 | 0 |

The selector improved accuracy 96/199 to 103/199 versus cross-key nearest scoring, and lowered Brier .2790 to .2656. But the trivial pooled prior still won on Brier (.2648) and log loss (.7233). Exact key identity did not fix probability estimation with sparse labels; key prior and same-key nearest deteriorated, and naive Bayes was overconfident (67 wrong among 138 confident calls). Selection chose pooled for agent logs and education grading; cross-key for content moderation and finance ops. Full fit and per-method prediction CPU retained in report; selector costs are conditional replay across actually measured method scores, not separate dispatch measurement. Fit-only audit recomputed all 199 rows with alternative similarity and probability algebra; corrupted row rejected. Four predictive/split gates passed and the selector-vs-prior gate failed, plus audit gate passed (5/6 total). No actual operational decisions, general calibration guarantee or power measurement.
