# X26: fresh BANKING77 open-intent test

[Protocol](../../docs/banking-open-set-proving-ground.md), [frozen calibration](../../benchmarks/banking_open/calibration.json), [report](report.json). Original PolyAI BANKING77 author-provided data (Casanueva et al., 2020, CC BY 4.0). The official test split is new to this lab; the unknown/known role partition was designed here. This is not the published closed-set result.

| Gate | Known coverage | Accepted known accuracy | Unknown-intent rejection |
|---|---:|---:|---:|
| Ungated | 100% | 91.30% | 0% |
| Score | 59.02% | 98.73% | 88.44% |
| Centroid | 39.45% | 96.16% | 91.36% |
| Combined | 60.06% | 98.61% | 87.44% |

**Hypothesis not supported.** The combined gate accepted 89 more correct known routes, but rejected 31 fewer unknown cases, missing the registered 90% target rejection and improvement conditions. The centroid alone clears the pooled target threshold but discards 1,879 more correct known routes than the score gate and lowers selective accuracy. Neither approach dominates. Worst target recall is 80% for score and combined, 86.17% for centroid alone. Three of five fold thresholds yield exactly the same score and combined test counts; the two looser-score combinations increase false acceptance. A cheap classifier is attractive for a specialist's suggestions, not for autonomous permission.

Five fitted models total 1.155 s, centroid computation 0.343 s; official test scoring 0.131 s, centroid computation another 0.052 s (same vectorization). Compressed model+centroid files 1.18–1.28 MB each; local elapsed only. Fifteen normalized exact fit/test text overlaps counted across folds, retained per protocol. All 3,080 fixed test rows are target once and known three times, 12,320 indexed decisions per policy, not independent repetitions. No raw utterances are published; base64 stream stores pairs of uint8 label index (alphabetical categories) and bits 1/2/4 for score/centroid/combined acceptance. All fold aggregates checked by separate recount and four deliberate invalid controls.

Next: retain the score gate as a lean comparative baseline, treat abstentions as first-class review work, and use independently checked evidence before any execution. A learned semantic representation (see source paper, not reproduced here) is a different hypothesis that needs a new frozen evaluation rather than tuning the same test.
