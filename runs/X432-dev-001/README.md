# X432 — NESTful dependent arithmetic plans at 1 and 4 Dory loops

**Completed, 2026-12-28. Four of six registered gates pass; do not adopt deeper recurrence on this task.** [Frozen protocol](../../docs/nestful-depth-experiment.md), remote freeze `88a9c288ab89f567d3a1befba285cce8062eeafa`. Source: [NESTful/MathQA data](https://github.com/TathagataChakraborti/NESTFUL/blob/fc2c4123e73500a56185a5fb354f05d1c8b4890c/data_v2/nestful_data.jsonl) pinned Apache-2.0 JSONL; 12 input/signature-only hash-selected rows, no gold-based selection. All 12 independently executed publisher sequences reproduce the provided numeric gold under our bounded local arithmetic evaluator, and all have dependencies. Two publisher sequences exceed the six-call proposal cap; keep them in the denominator. Public development cohort, not blind or representative of the full benchmark.

| Actual Dory2 Q4 | 1 loop | 4 loops |
|---|---:|---:|
| Greedy attempts | 12 | 12 |
| Complete JSON (brace stop) | 12 | 12 |
| Executable plans | 10 | 7 |
| Executable with dependency | 5 | 5 |
| Exact canonical sequence | 0 | 1 |
| Terminal numeric match | 0 | 1 |
| Strict accepted (both + dependency) | 0 | 1 |
| Input tokens | 2,945 | 2,945 |
| Output tokens | 577 | 504 |
| Per-case CPU sum (s) | 577.746 | 1,154.663 |
| CPU seconds per strict accept | unavailable | 1,154.663 |
| Cold-load CPU / wall (s) | 1.948 / 1.950 | 0.832 / 0.837 |

One gain, no regressions; 4 loops use 99.9% more CPU across the cohort with fewer output tokens. Strict acceptance denominator is zero for baseline, so the registered efficiency gate fails, not an infinite or zero ratio. All 24 actual runs completed their JSON; grammar cannot prevent self/forward references without position-aware dynamic constraints and cannot enforce correct intent. 17 executable plans produce just one matching numeric outcome. Six-decimal relative/absolute test, not a general proof of mathematical correctness.

**Adversarial acceptance:** independently normalized the 12 reference traces; all 36 unknown-tool, first-step self-reference and missing-argument mutations reject before outcome comparison. All 12 semantically wrong add-one suffixes execute successfully but fail both terminal numeric and strict reference checks. Thus syntax, typed execution and semantic acceptance are separate. Repeated audit of captured outputs is identical except fresh audit CPU timing; no second inference. The source answer/trace is the fixed external-label grader, not a runtime authorization oracle.

**Gates:** source reference answer 12/12 (pass); depth gain +1 rather than +2 (fail); no regression (pass); CPU/correct with nonzero denominators (fail); rejection of structural mutations (pass); semantic corruption rejection (pass). No positive depth adoption. Exploratory inspection after scoring: e.g., both model arms emitted self-references in some first calls; successful four-loop plan used multiply then divide to solve a worker-days word problem. Wrong executable plans commonly choose plausible operations with incorrect numerical relationships. Neither output grammar nor deeper recurrence establishes the actual reasoning goal.

The [EMNLP 2025 paper](https://aclanthology.org/2025.emnlp-main.1702/) distinguishes exact sequence from execution win rate; its Table 2 compares direct and ReAct with mixed results. Our compact grammar, small arithmetic-only slice, local evaluator and strict gate are not its official full-benchmark evaluator. No original upstream Python functions were executed. No code domain, tools with external side effects, larger baseline, power or generalization claim.

Shared compile, source selection, both model loads and all forwards wall 302.83s; child CPU 1,736.90s; child max RSS 3,441,112 KiB; source selection CPU 0.237s; first audit CPU 0.108s, excluding download/runtime build outside run. Each full prompt is identical across depth; no corrections or retries. No paid compute.

## Reproduce

Fetch pinned NESTful JSONL (SHA in protocol), restore same pinned Dory and runtime (see [X431](../X431-dev-001/README.md)), then:

```sh
python3 -m tools.x432_nested_probe /tmp/nestful.jsonl /tmp/models /tmp/x432
python3 -m tools.x432_nested_audit /tmp/nestful.jsonl /tmp/x432
python3 -m unittest discover -s tests -p test_x432_nested.py
```

Next: fresh hash-selected disjoint cohort, compare one-shot plans against incremental typed next-action execution, with previous results, position-aware available reference grammar and end-of-plan selection. Both arms must receive the same tools and fixed total generation/CPU budgets; register direct scalar comparator separately from plan correctness if used. Do not tune on this slice. A baseline with no correct accepted outcomes is a signal to improve the interface/competence, not merely increase loops.

Verification: four targeted tests and 390 full-suite tests pass; corpus 3,669 records, 52 pinned resources, preregistration and links validate. Derived findings/frontier/site regenerated; diff whitespace check passes.
