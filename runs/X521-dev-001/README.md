# X521: real table questions, exact execution, limited interpretation

**Result: 5/6 gates.** No autonomous interpretation adoption. From 1,147 FinQA test questions, only 42 (3.66%) satisfy the frozen X520 two-integer-cell contract. This is source-assisted qualification on a previously used public split, not a pristine holdout. See [frozen protocol](../../docs/compound-worker-finqa-protocol.md).

| Per replay | Count |
|---|---:|
| Unsupported program | 1,022 |
| Ambiguous/missing cells | 75 |
| Evidence outside contract | 7 |
| Unsupported operands | 1 |
| Admitted, publisher answer independently agrees | 42 |
| First-cell baseline exact top-1 / top-5 | 1 / 3 |
| Lexical exact top-1 / top-5 | 17 / 30 |
| Wrong top-1 proposals held | 25 |
| Verified reference current v1 / v2 | 42 / 42 |
| Wrong-op, wrong-cell, wrong-source controls blocked | 126 |
| Swapped subtraction controls blocked | 36 |
| Stale read and publication blocked | 84 |

Lexical top-5 71.43% misses the preregistered 75% threshold, despite improvement in top-1 from 2.38% to 40.48%. Across all questions lexical top-1 covers just 17/1,147 (1.48%). No wrong numeric agreement observed among either top-1 policy in this admitted subset; deliberately wrong-operation controls offer the correct numeric result yet the adapter holds them. All candidate and reference publications require an annotation-derived fixture contract. The adapter does not establish what a real user intended.

Two orientations give identical non-timing digest; per replay CPU 0.588/0.552 s, wall 0.588/0.553 s, ranking CPU 0.026/0.013 s, source read/parse shared 0.291 s. These are local CPU costs, not a comparative efficiency claim. No power, real human feedback, neural model inference or production service. The source split is public and known, original records not redistributed. Portal/contract signatures are fixture only; public annotations may contain semantic errors.

Source: [publisher repository](https://github.com/czyssrs/FinQA/tree/0f16e2867befa6840783e58be38c9efb9229d742), test SHA recorded in result. Run:

```sh
python -m tools.x521_finqa_worker /path/to/test.json runs/X521-dev-001/result.json
```

Next: diagnose the unsupported program classes and use a new disjoint dataset for a checked typed DAG covering exact decimal arithmetic, explicit units and safe division. Keep proposals and authorization independent; do not tune X521 after seeing these outcomes.

Verification: corpus (4,475 records), preregistrations, resources (61), generated artifacts and internal links checked; full pinned dependency regression 562 tests, 561 passed and one skipped. Git diff check clean.
