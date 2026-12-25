# X82: supervised teacher vs verifiable policy gradients

Two authored arithmetic construction families, 512 training and 128 separate evaluation tuples each, four seeds. Goal is an exact target from five ordered integers and four left-associative operations. All targets reachable; full enumeration has 81 candidate sequences. No external dataset or LLM fine-tuning.

| Mix | Terminal candidate cap | Lex | Random | REINFORCE | Learned baseline | Supervised teacher |
|---|---:|---:|---:|---:|---:|---:|
| M | 1 | 0.00 | 0.78 | 9.96 | 10.55 | 16.41 |
| M | 4 | 5.47 | 5.47 | 19.53 | 20.31 | 28.32 |
| M | 8 | 10.94 | 10.94 | 32.42 | 34.38 | 46.09 |
| U | 1 | 0.78 | 0.78 | 3.13 | 2.93 | 6.45 |
| U | 4 | 7.81 | 5.47 | 10.55 | 10.94 | 30.66 |
| U | 8 | 17.97 | 14.06 | 19.73 | 18.75 | 52.93 |

Percent goal success. Exact scan 100% on both (256/256). At width eight, supervised 52.93%/46.09% vs REINFORCE 19.73%/32.42%, learned baseline 18.75%/34.38%. All learned methods beat the random comparator at the same terminal cap, but exact scan is trivial and stronger. Value baseline gives inconsistent improvement. Teacher forcing produces all valid trajectories by construction and is not a comparable autonomous training success rate. Teacher required 17,678/25,656 terminal verifications to label each mix (repeated labels in 32 epochs); RL each 16,384 sampled returns/model. Each actor has 432 parameters. At beam width 8, each model uses 20 actor-forward states before up to eight terminal verifications; cost per terminal candidate is not comparable to exact scan. In a separately labeled posthoc timing on one seed, exact scan median .00836/.00781s and supervised beam8 .04061/.03952s per 128 tasks, including receipt hashing; exact solved all, beam 73/59. Favor exact search on these tasks, teacher imitation if a bounded proposer is genuinely needed.

## Reproduction

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python tools/verifiable_policy_gradient.py fit /tmp/x82-frozen.b64
cmp /tmp/x82-frozen.b64 runs/X82-dev-001/frozen.b64
python tools/verifiable_policy_gradient.py eval /tmp/x82-frozen.b64 /tmp/x82-rows.b64
python tools/verifiable_policy_gradient_audit.py /tmp/x82-frozen.b64 /tmp/x82-rows.b64 /tmp/x82-report.json
cmp /tmp/x82-report.json runs/X82-dev-001/report.json
cat runs/X82-dev-001/rows.b64.part* > /tmp/x82-restored.b64
cmp /tmp/x82-rows.b64 /tmp/x82-restored.b64
```

11,008 outcomes across 256 distinct evaluation instances within mixes, 7 corrupt controls rejected, independent integer calculator, task generator and separate beam verifier agree. Actor gradient finite differences across 432 parameters max abs error 6.91e-12. Candidate and refit archives byte identical. Registered 79b9891aa0becaa3764912072d6c44806eebd828, frozen weights and implementation 85aa916dbc099cc1d3500c9dffb75ab61f89f203. Repo audit import alias aligned after freeze only. SHA-256 frozen base64 d017cd32c0dd7db61ec65d2c7ae0021ee7c05e7cbbc8ef2eca5a49149ade4a19, result base64 5a9f540310390943652c6d2673b38d6e80ce13229aa73f13712042116a724fc2. Fit wall 2.124s, candidate 2.525s, audit 1.476s; cumulative child peak 33,152 KiB. No measured power.

Named deviation: one RNG handles both epoch permutations and sampled actions. Same initialized actor and exact sample counts across methods, but after first batch/epoch the minibatch order can differ between supervised and RL. Do not interpret as strictly paired ordering. Next freeze separate sampling and order RNGs; compare process/terminal reward or independently checked curriculum with equal total verification budgets on a new task family. Learned baseline here is Monte Carlo, not source A3C. Source [Mnih et al.](https://arxiv.org/abs/1602.01783v2) §3 baseline and §5.1 Table 1 (source-reported Atari results, not reproduced).
