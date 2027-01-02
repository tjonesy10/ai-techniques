# X688: closed-cohort direct-proof routing diagnostic

[Preregistered protocol and implementation](https://github.com/tjonesy10/ai-techniques/commit/e770739b73cd6ec91c54ecfd1b3d0659d27302ad). All 12 X687 stored rows and four prior arm counts reproduced from source-bound context and committed paired choices; four corruptions rejected. This is a retrospective diagnostic on already-scored qualification examples. The 19 reserve outputs remain untouched. No new model forwards and no reproduction of raw inference logs (only committed hashes and choices were available).

| Supplied facts | Direct reference | Other reference |
|---:|---:|---:|
| 2 | 6 | 0 |
| 4 | 0 | 3 |
| 5 | 0 | 2 |
| 6 | 0 | 1 |

| Candidate policy | Exact reference | Unmatched | Hold |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 12 |
| Always direct | 6 | 6 | 0 |
| One leaf only | 0 | 0 | 12 |
| At most two supplied leaves | 6 | 0 | 6 |
| Unique literal match | 0 | 0 | 12 |
| Dory one loop | 0 | 0 | 12 |
| Dory two loops | 1 | 0 | 11 |

The empirical fact-count grouping oracle attains 12/12 route labels and six exact direct candidates without unmatched outputs. This is a dataset structure effect: Task 1 supplies the reference-relevant leaves rather than noisy retrieved evidence, so leaf count can reveal the author's proof structure. It does not validate entailment, prove decomposition necessary, or establish a general classifier. The at-most-two rule was fixed before this diagnostic but evaluated on a closed cohort; do not treat it as a generalization win. Dory took 677.30 inference CPU seconds to match one reference in X687, while all X688 replays and controls together consumed 0.468 CPU seconds, 0.470 wall seconds, peak child RSS 15,012 KiB. Different workload and retrospective labels preclude speedup claims.

Two byte-identical diagnostic replays, 16 targeted tests, seven repository checks. Replay: `python -m tools.x688_entailment_count ../entailmentbank/dev.jsonl ../x688-private runs/X687-dev-001/choices.json runs/X687-dev-001/summary.json`. Next freeze at-most-two and always-decompose alternatives on the previously untouched 19 reserve rows, independent candidate freeze and grade; test structural shortcut transfer only, without claiming semantic proof credibility. If the cheap shortcut transfers, a distinct noisy-context proof task is needed to measure actual evidence reasoning.
