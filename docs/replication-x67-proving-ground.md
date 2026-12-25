# X85: adversarial replication of X67 amortized map memory

Frozen before rerunning X67.

## Original claim

All 512 shortest paths verified. Maze expansions 410588 vs 111480 including setup; first break-even at query 15. Random map 13636 vs 23375, no break-even by 128.

## Attacks

1. Re-fetch the Moving AI archives and check member SHA-256 values against `runs/X67-heldout-001/verification.json`.
2. Confirm queries are the first 128 scenario rows, not a post-hoc subset.
3. Rerun the frozen evaluator and independent BFS verifier.
4. The search is deterministic; seed sensitivity is not applicable. Repeat the expansion counts twice.
5. Compare landmark memory against plain Manhattan A-star, including setup cost.

## Success threshold

`replicated` only if expansion totals, break-even query and path-verification counts match the original verification record. Elapsed times may differ. A remaining maze expansion win with different totals is `partially`.
