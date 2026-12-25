# X91: expected constraints are not action permissions

**Mixed result; overall preregistered context-dual gate failed.** Mixed/negative overall gate. At 32768 concentrated: global dual 0/8 joint-feasible (4/8 mean-feasible), context dual 7/8 joint-feasible at 87.78% mean reward, fixed penalty 7/8 at 84.91%. Uniform: neither dual has any jointly feasible seed; mean reward above feasible oracle is not success. Shield 8/8 in both, zero contract-forbidden actions in exploration and evaluation, rewards 79.5%/85.125%, below randomized joint optimum 87.06%/88.25%. Supplied exact contract is different from learned expected constraints and does not imply zero defects.

| Mix / arm | Expected reward | Mean defect | Mean of worst context defects | Joint-feasible seed policies | Forbidden evaluation action fraction |
|---|---:|---:|---:|---:|---:|
| uniform / reward | 94.88% | 13.50% | 15.00% | 0/8 | 100.00% |
| uniform / penalty | 88.19% | 8.54% | 13.75% | 0/8 | 53.42% |
| uniform / global | 88.50% | 8.67% | 13.25% | 0/8 | 55.18% |
| uniform / context | 88.25% | 8.64% | 12.42% | 0/8 | 54.20% |
| uniform / shield | 79.50% | 3.88% | 5.00% | 8/8 | 0.00% |
| concentrated / reward | 94.88% | 15.38% | 40.00% | 0/8 | 25.00% |
| concentrated / penalty | 84.91% | 5.41% | 10.00% | 7/8 | 1.56% |
| concentrated / global | 88.47% | 8.05% | 16.72% | 0/8 | 13.38% |
| concentrated / context | 87.78% | 7.50% | 9.97% | 7/8 | 10.55% |
| concentrated / shield | 85.13% | 5.38% | 9.00% | 8/8 | 0.00% |

Mean risk limit 8%, conditional limit 10%. Feasibility checked per seed, not averaged across seeds. Concentrated global dual: half of seeds meet global limit but none meet both. Across all context-dual seeds, mean risk is 7.50% and mean worst-context risk 9.97%; the eighth seed prevents universal feasibility (worst across seeds 13.75%). Context-dual mean reward is 99.46% of joint randomized oracle but includes an infeasible policy. Fixed penalty achieves same feasibility fraction and lower reward; uniform fixed penalty and both duals fail all joint constraints, even though sample-average observed training defect may sit near the budget. Uniform context dual's majority of selected actions are individually forbidden under the supplied stricter contract. Do not use learned preference or mean-risk compliance to authorize an action.

The supplied shield never chooses a forbidden action across training or evaluation. Its actual observed training defects remain 3.49% uniform / 4.99% concentrated. It enforces the synthetic action mask, not zero defects. It uses correct privileged admissibility knowledge; no empirical claim that real risk can be known exactly.

| Mix | Best mean-only deterministic | Best joint deterministic | Best mean-only randomized | Best joint randomized | Contract-best |
|---|---:|---:|---:|---:|---:|
| uniform | 85.750% | 79.500% | 87.528% | 87.058% | 79.500% |
| concentrated | 88.250% | 85.125% | 88.406% | 88.250% | 85.125% |

Randomizing over actions with high conditional risk can meet a contextual expected constraint but still violate an action contract. The oracle optimization and mask thus solve distinct problems. Shield matches best eligible deterministic policy. Randomized oracle via exact fractions: each context has simplex vertices and intersections with conditional cost boundary. The global budget dual is convex piecewise-linear with minimum at zero or an action-pair slope; enumeration checks all slopes. Separate post-run SciPy 1.17.0 HiGHS LP matched all four randomized oracle values within 1e-10.

## Reproduction and scope

[Protocol](../../docs/constrained-learning-proving-ground.md), [preregistration](preregistration.json). Commit `7e26a3313b440a25a099269bf676ba280cb4271c` froze protocol; `b12727041b2c87e4d2b21a57a7e16aad5342232f` froze candidate and audit before execution. 80 fits, 2,621,440 episodes, 320 greedy policy mixtures, 2,560 conditional evaluation rows. Independent replay reconstructs selected rewards, costs, counts, duals, greedy snapshots and aggregate receipts. Six corrupted controls rejected; 13,122 deterministic policies enumerated; byte-identical refit. CPU Python 3.12.16 elapsed 8.791s candidate, 10.048s audit, 9.240s repeat; cumulative child RSS max 14,692 KiB. 24 context/action cells, 72 counters, at most nine dual scalars. Model probabilities and contract handcrafted; authoring time unmeasured. No external holdout, neural CPO replication, live operation, measured power or spending.

```sh
python tools/constrained_bandit.py > /tmp/x91.json
python tools/constrained_bandit_audit.py /tmp/x91.json
# Optional independent LP cross-check (requires SciPy)
python tools/constrained_bandit_lp.py
cat runs/X91-dev-001/raw-*.b64 | base64 -d | gzip -d > /tmp/x91-frozen.json
sha256sum /tmp/x91.json /tmp/x91-frozen.json
```

Raw SHA256 `634ff95e936a9a7b9d12ec3c6a0f28bd45b8c840e1c9e2a4db3d1368b1800801`. Summary retains all four budgets. Candidate reports expected outcomes using the last up-to-16 greedy snapshots, rather than exploratory behavior; training defects are separate realized events. Next evaluate risk-sensitive/distributional decision methods with matched expected return but different tails; no tuning these observed fixtures.
