# X95 development run: successor features and changing goals

**Registered gate failed.** Registered gate failed: stable GPI regret 0.06163 vs empirical replanner 0.02425 (required <=0.04668), although GPI improved nearest source by 0.30633 mean return and all eight seed means. GPI exceeded best whole source on average by 0.23904 but lost on some individual true-model starts. Under action-row drift GPI regret rose to 0.66629, planner 0.68323; neither stale model is reliable. Fast per-goal GPI (~21.4µs vs ~45.7µs) costs 36,864 bytes plus source policies vs 3,456-byte model and ~529µs precomputation. Nominal timing crossover ~22 goals, not quality matched; prefer model replanning on this tiny problem, and invalidate transfer state when dynamics change.

| Mean expected discounted return (8 seeds × 8 objectives × 12 starts) | Stable | Shifted dynamics |
|---|---:|---:|
| random | 1.81962 | 1.81962 |
| nearest | 3.69853 | 3.19539 |
| best | 3.76582 | 3.21087 |
| gpi | 4.00486 | 3.38519 |
| planner | 4.04224 | 3.36825 |
| stable_oracle | 4.06649 | 3.42084 |
| drift_oracle | 3.38530 | 4.05148 |

Each seed contributes 1,152 sampled training transitions (9,216 total), shared by every nonprivileged method, no extra goal-specific interaction. The empirical model estimates 32 observations per state/action. The target reward vectors are supplied. In stable conditions all eight paired seed means favored GPI over nearest-source; GPI's true model worst per-start disadvantage vs best source was -0.35622. Under drift two of eight seed means lost to nearest and worst disadvantage vs best was -2.10772. Source theorem concerns exact or bounded-approximation action values under shared dynamics, not a guarantee of this empirical model under drift. This is a negative test of a strong preregistered regret threshold, not a refutation of SF/GPI.

## Reproduction and audit

Protocol: [design](../../docs/successor-feature-proving-ground.md); [registration](preregistration.json). Registration commit `a5c2da755160c2e970d87ab9d39e68c3efe2003a` and frozen implementation `bdd85c5731f4a222bd1c056e41e458adcee87979` preceded execution.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python tools/successor_transfer.py /tmp/x95-result.json /tmp/x95-timing.json
python tools/successor_transfer_audit.py /tmp/x95-result.json
cat runs/X95-dev-001/receipt.part*.gz.b64 | base64 -d | gzip -d > /tmp/x95-original.json
cmp /tmp/x95-original.json /tmp/x95-result.json
```

Independent scalar backward recursion confirms greedy policy choices (allowing tied actions); explicit forward distribution propagation checks 10,752 expected returns including all comparator/oracle rows. Counts independently regenerated and five tampered receipts rejected. Candidate repeat byte-identical, SHA256 `1f62649e2bdedf317088aa93709768f27dc7a78440c7c1011bf792814af5e1bf`. Candidate 0.332s, audit 10.309s incl corruption controls, repeat 0.323s. Cumulative child peak 35664 KiB. Timing medians are warm per-goal construction only; shared data collection excluded equally, no actual energy. Precompute 529µs, GPI 21.4µs, model planner 45.7µs; nominal crossover 22 goals, unequal quality and noisy submillisecond measurements. GPI array 36,864 bytes plus 3,072 source policy bytes, model array 3,456 bytes; excludes common features/runtime.

## Limits and next step

Authored 12-state, three-action finite-horizon models with supplied feature basis and reward weights, balanced access to each state/action, only eight seeds and fixed target vectors. No neural or model-free successor learning, external benchmark, or goal inference. Shared empirical dynamics rather than exact dynamics; GPI guarantees do not apply unchanged under model errors or changed dynamics. Drift is deliberately abrupt, not learned or detected. Microtimings noisy; shared transition acquisition omitted from incremental comparison but equal; array payload excludes Python overhead and features held in common. No power measurements. Next test larger independently authored or external tasks with many reward changes, same quality target, dynamics-version invalidation, and measured end-to-end economics. Avoid tuning current objectives.
