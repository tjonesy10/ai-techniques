# X683 development metadata diagnostic

Protocol: [frozen design](../../docs/entailmentbank-duplicate-diagnostic.md); preregistration and implementation commit `c3e6949ff43dfcc6b7794cb7df09009ff8a24e3f`. Exact X682 source pins and prior QASC/SciQ question columns replayed unchanged.

| Split | Rows | Distinct IDs | Repeated ID groups | Same normalized question |
|---|---:|---:|---:|---:|
| Train | 1313 | 1308 | 5 | 5 |
| Dev | 187 | 187 | 0 | 0 |
| Test | 340 | 339 | 1 | 1 |

No cross-split IDs; one exact normalized question shared by train/test, none involving dev. No normalized dev question overlap with pinned QASC/SciQ. All 187 dev rows provisionally pass question-only exclusion; **cohort admission remains HOLD**. Repeated IDs could represent distinct annotations; no proofs or labels selected and no claim about annotation semantics. Exact normalized question novelty is not semantic or fact-level novelty. X682 remains a failed strict gate.

Two byte-identical replays, independent algorithmic recount, six focused and six prior controls, 2.867 CPU seconds, 1.275 wall seconds and 79,832 KiB child peak RSS. No model inference. Reproduce from exact source files with `python -m tools.x683_entailment_duplicates ../entailmentbank ../qasc ../sciq`; test with `python -m unittest tests.test_x683_entailment_duplicates tests.test_x682_entailment_source`. Seven repository checks passed. See [summary](summary.json).

Next: freeze a separate strict fact-level component audit on explicit leaf statements, disjoint from prior closed QASC/SciQ evidence and across EntailmentBank splits, excluding all connected duplicate/repeated components. Only then qualify explicit-step evaluation; no model tuning or assessment scoring on this diagnostic.
