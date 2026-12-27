# X341: Share identical feature matrices across candidate classifiers

[Frozen protocol](../../docs/shared-feature-reuse-protocol.md). 4,096 normalized distinct real texts, all excluded from X339 selected blocks, 16 tasks of eight labels across Banking77 and CLINC. Shared implementation reuses TF-IDF within an identical train/evaluation split and feature family; classifier heads always refitted. The same benchmark sources and labels may have been seen in earlier studies; not a new domain. Five repeats of every arm, rotated order, exact deterministic row equality across repeats.

| Arm | Held transfer correct | Good releases | False releases | Classifier fits | Vectorizer fits | Constructed train/dev nnz | Median transfer CPU s | Median warmup CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| reset_separate | 1358/1440 | 15 | 0 | 60 | 60 | 452,056 | 0.511277 | 0.077117 |
| reset_shared | 1358/1440 | 15 | 0 | 60 | 47 | 380,619 | 0.457128 | 0.049497 |
| screen_separate | 1359/1440 | 15 | 0 | 150 | 150 | 689,593 | 0.863263 | 0.078993 |
| screen_shared | 1359/1440 | 15 | 0 | 150 | 78 | 391,740 | 0.606671 | 0.052339 |

Preregistered gates: 6/7; failures: beat_shared_reset_cpu. Shared-screen transfer CPU 0.703× separate-screen and 1.327× shared reset. Vectorizer fits 78/150 relative to separate screen. Constructed sparse nonzero elements are a proxy for transform work, not peak RAM. All five repeat-specific timing samples retained; per-policy decision CPU includes selected witness and all candidate fitting/scoring including the screen; hidden scoring separate. No energy measurement. Local comparison, no external action.

Audit independently recomputes 64 policy/task rows and 64 prediction hashes with 452 classifier fits; deliberate altered hash rejected. The five original repeats comprise 2260 classifier fits, excluding audit. No trained coefficients transferred across tasks.

[Report](report.json) · [Audit](audit.json) · [Rows](rows.jsonl) · [Frozen manifest digest](manifest.sha256)
