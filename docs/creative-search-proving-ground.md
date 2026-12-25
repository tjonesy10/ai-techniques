# X10: verified bounded composition search (development)

What is the smallest experiment that forces a generator to trade off useful new capabilities against resource constraints, and an evaluator to independently confirm the result? Use synthetic weighted component selection. This is combinatorial synthesis, not broad creativity or an actual neural architecture.

## Frozen problem distribution

24 public instance seeds 100–123. Each instance has 12 components with integer costs 1–6, covers 1–4 of 9 differently weighted requirements (1–8), budget drawn uniformly 10–15, pairwise incompatibilities sampled independently with probability 0.12. The seed generator in benchmarks/composition/fixtures.py is frozen before execution; all subsets are candidates. Objective lexicographic: maximize total weight of unique covered requirements, then minimize cost. Budget and incompatibility constraints hard. No reward for self-reported scores or number of proposals. An empty subset is valid but poor. No actual energy units.

## Alternatives

Count every scoring attempt (including invalid and repeated candidates); no caching. Compare:
1. Deterministic density greedy, stop when no positive marginal score (at most 160 evaluations).
2. Uniform distinct random subsets, best of 160 including empty.
3. Multi-start greedy, same 160 attempts, first deterministic then randomly choose among top three feasible marginal-density additions.
4. Local repair, same 160 attempts starting from deterministic greedy, toggle one or two random components, retain improvements; every 16 remaining attempts try a random restart. Preserve best seen across restarts.

Exact enumeration of all 4096 subsets with a separate set-based verifier, authored by the same contributor (not independent authorship), establishes optimum and checks every internal bitmask score. Final candidate independently verified from component IDs, recomputing coverage, cost and incompatibilities; compare its score rather than accepting self-report. Deliberate controls: duplicate IDs, boolean index, unknown ID, over budget, incompatible pair, malformed object. Positive controls known weighted score and overlap counted once. Stop if verification mismatch or judge fails. Evaluation budget is equal for variants 2–4; greedy can stop early. No time/energy comparison. Oracle evaluations outside candidate budget and never accessible to generators.

Predeclared hypotheses: local repair improves mean coverage regret relative to random search; repeated greedy and local repair both beat single greedy on secondary optimality/cost more often than they lose. If multi-start beats local repair, favor simpler search. Report paired wins/ties/losses against **each** baseline, optimum matches, total coverage regret, cost regret only at optimum coverage, invalid proposals, actual scoring attempts, unique candidates, and per-instance final subsets with exact optima. No statistical generalization: 24 public generated cases; not separately authored holdout. A solution distinct within this toy search space is not prior-art novelty. This is a first X03/X06 gate for objective verification and budget accounting, not their completion. Run `python3 benchmarks/composition/evaluate.py --out runs/X10-dev-001/report.json`.

## Actual development outcome

[Run report](../runs/X10-dev-001/report.json): all 96 final solutions feasible, all 98,304 subset scores agreed with separate verifier, six negative controls rejected. Single greedy reached exact optimum on 12/24 with 1,156 scoring attempts total; uniform random 3/24 with 3,840; multi-start greedy and repair both 17/24 with 3,840. Coverage regret (sum of optimum minus achieved weighted coverage) was 32/81/12/20, respectively. Repair vs multi-start: 4 wins, 18 ties, 2 losses under the frozen lexicographic objective; multi-start nevertheless has lower total coverage regret and fewer invalid attempts (966 vs 1,854). No uniform winner. The simpler single greedy baseline often suffices and uses ~30% of the evaluation calls. Full-coverage labels in the JSON mean matching *optimum attainable coverage*, not necessarily all nine requirements. Cost-regret sums are conditioned on reaching optimum coverage, with different denominators; never compare them alone. Next: cost-aware stopping and exact or constraint-programming baselines on larger generated tasks where exhaustive search is infeasible; judge genuinely distinct useful outputs, not only objective scores. No general creativity or actual AI architecture improvement claimed.
