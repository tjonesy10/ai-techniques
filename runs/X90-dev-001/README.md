# X90 development run: temporal options

**Negative result at the registered budget.** Both registered return gates failed. Stable at 4096 fixed -17.10 versus primitive -14.40; changing interrupted -17.17 versus fixed -16.18. At 32768 all arms complete all tasks, options reduce high-level decisions (stable 2.775 vs 4; changing 4.65 interrupt vs 6.025 primitive) but interrupt checks add work and eliminate stale-option steps without improving return. Exact primitive oracle -4/-6; prefer exact planner when model known.

| Task / arm | Return at 4096 | Success at 4096 | Mean top-level decisions at 32768 | Return at 32768 |
|---|---:|---:|---:|---:|
| stable / primitive | -14.400 | 60.00% | 4.000 | -4.000 |
| stable / fixed | -17.100 | 48.75% | 2.775 | -4.000 |
| stable / interrupt | -17.100 | 48.75% | 2.775 | -4.000 |
| changing / primitive | -14.500 | 63.75% | 6.025 | -6.025 |
| changing / fixed | -16.181 | 54.37% | 4.775 | -6.162 |
| changing / interrupt | -17.169 | 48.75% | 4.650 | -6.200 |

At 4096, fixed stable reduces top-level decisions from 8.4 to 7.4125 but loses return. Changing interrupt eliminates within-option stale-direction steps (fixed 0.09375 per episode) but loses return. At 32768 all policies achieve 100% completion; changing interrupt averages 2.13125 extra checks, 4.65 decisions, 6.2 primitive steps; primitive 6.025 decisions/steps. Counting a check as a decision is not a latency measurement, so fewer high-level decisions alone cannot establish efficiency. All macro and primitive policy classes share the optimal expected return (stable -4, changing -6). There is no benefit to learning if this model is already known.

Macro training updates at 32768 averaged 22,694 fixed vs 32,768 primitive on stable; changing interrupted averaged 23,247 updates plus 13,843 termination checks. Dense logical table 504 vs 1008 Q cells (actual dictionary sparsity not measured). The candidate checks termination after each nonterminal macro step, including the final one; reported checks include this redundant work. Reset stream seed paired, but different episode lengths cause different draws consumed. At each checkpoint, an unfinished macro is truncated with bootstrap and new episode begins. Supplied option development and state design are not free; no learned termination or neural option-critic.

## Verification and reproduction

Protocol and preregistration: [protocol](../../docs/temporal-options-proving-ground.md), [frozen registration](preregistration.json). Protocol commit `56a78d46bb6fa5bcfc553ab4e1d60c5c73ce35ea`; implementation freeze `38a025711b8556526d54a9ffec776339df233ddd` before training. 48 fits, 1,572,864 transitions, eight seeds. Independent simulator checks 192 greedy snapshots / 2,880 census outcomes plus six outcome corruptions. Additional post-run explicit macro oracle checks 1,080 states, confirms primitive upper bound. Byte-identical refit. No independent Q training implementation; full evaluation census is development only, not held-out external benchmark.

On CPU Python 3.12.16:
```sh
python tools/temporal_options.py > /tmp/x90.json
python tools/temporal_options_audit.py /tmp/x90.json
python tools/temporal_options_oracle.py
cat runs/X90-dev-001/raw.json.gz.b64 | base64 -d | gzip -d > /tmp/x90-frozen.json
sha256sum /tmp/x90.json /tmp/x90-frozen.json
```
Candidate 2.019s, replay audit 0.114s, repeat 2.070s elapsed; cumulative child peak RSS 11,248 KiB. Receipt and summary include all budgets and seed ranges. Raw SHA256 `93de3dc1353b9d4804406b18bcfc74db2df52be299c2dc4714b46f45ba891c7b`. No measured power or cost dollars. Oracle cross-check added after measured run, not included in timed receipt. No human or external task actions.

Next: test reusable options across a genuinely different task distribution with comparable pretraining/setup included. A more useful next RL family is constrained / risk-sensitive decision learning, where return alone does not define acceptable outcomes. Do not tune X90 against these observed results.
