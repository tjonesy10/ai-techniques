# X40: Recovery after a completed environmental move

X39 showed that a single unexpected action invalidated every cached suffix. Test whether a completed move allows reuse, including skipping obsolete actions or bridging into a later suffix. This is not a real external action or a general PDDL test.

## Frozen protocol

Use the original MIT PlanBench repository at fc638a1aff7df3fe7a1a1d289fa2c04cc24dc284, same blocksworld domain as X39, but 16 disjoint generated_basic instances: 17, 33, 47, 67, 83, 101, 127, 149, 167, 193, 233, 269, 319, 367, 419, 479. Fetch only after registration, record source SHA-256 and Git blobs. Generate an optimal original plan using uniform-cost search. At positions 0 and the largest even position <= half its length (deduplicate), enumerate every legal two-action nonidentity environmental move. No unchanged controls in main denominator. Preserve the original suffix, not a replanned suffix.

Compare four policies:
* Fresh uniform-cost search from new state (optimal).
* Whole suffix if valid and goal-reaching, otherwise fresh.
* Shortest valid tail of original suffix (including empty), otherwise fresh.
* Search all distinct states within two actions, including root; choose minimum bridge+valid tail length, ties lexicographic by plan; otherwise fresh. Regression of positive goal and preconditions yields exact suffix entry requirements under the frozen STRIPS semantics. Count expanded nodes and suffix-condition tests; include preparation and fallback in timed region.

An independent physical-stack simulator enumerates the full event set, checks every output plan and exact fresh optimum, and independently enumerates up-to-two-action prefixes with full replay of tails to verify bridge selection. Report goal validity, optimality, excess steps, counts of reuse, expansions, suffix tests and wall-clock time. Accept safety only if all output plans meet goal and verifier rejects deliberately corrupt plan/event. Support an efficiency hypothesis only if total elapsed decreases against fresh without excess steps; no claim of optimal shortcut if regret exists. Fixed order descriptive timing, correlated public tiny problems, no secret holdout, no model calls, no power measurements. Per-run 60 second timeout, existing 100k search node bound. Missing/invalid source or verification mismatch aborts rather than changing the sample.
