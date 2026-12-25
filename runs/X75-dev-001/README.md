# X75 development run: reinforcement learning sample efficiency

## Results

Mean exact goal probability across eight training seeds, in percent. The outcome is independent goal-reaching, not a reward proxy.

| Mix / transitions | Fixed safe | Fixed shortcut | Offline Q | Offline model | Online Q | SARSA | Online model | Exact oracle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A / 128 | 92.62 | 16.64 | 41.42 | 94.92 | 77.15 | 77.15 | 66.74 | 94.97 |
| A / 512 | 92.62 | 16.64 | 49.79 | 94.97 | 80.97 | 79.42 | 94.84 | 94.97 |
| A / 2048 | 92.62 | 16.64 | 68.85 | 94.97 | 88.59 | 88.90 | 94.97 | 94.97 |
| B / 128 | 41.99 | 61.41 | 66.42 | 78.86 | 68.33 | 67.88 | 75.62 | 84.17 |
| B / 512 | 41.99 | 61.41 | 67.39 | 82.46 | 74.49 | 73.88 | 81.90 | 84.17 |
| B / 2048 | 41.99 | 61.41 | 73.08 | 84.17 | 79.76 | 77.60 | 83.94 | 84.17 |

The empirical transition model reaches the exact known-dynamics optimum on average at 2,048 transitions in both mixes. In A, always-safe already reaches 92.62%; in B, neither fixed policy is sufficient. At 128 transitions, offline model beats online model in both mixes; random logging can cover more of the compact state-action space than the initially safe-biased online exploration. This is an observation on these tasks, not an off-policy theorem. At 2,048 transitions, offline model averages the oracle rate, not 100% success: stochastic failures and deadlines remain.

The model is supplied the correct stationarity assumption and pools counts across time, whereas finite-horizon Q/SARSA learn separate state-time entries. This is not a compute-matched comparison or a proof that model-based RL dominates. Offline Q is one pass, not a tuned strong offline baseline. Next run should ablate the pooled model prior (time-indexed empirical dynamics), use equal replay/compute allowances, and add a new nonstationary or more heterogeneous mix where that prior can fail. Return-conditioned policies, policy gradients, actor-critic, offline conservative methods and multi-agent methods are still untested here.

## Reproduce

From the repository root with Python 3.12:
```sh
python tools/rl_sample_efficiency.py /tmp/x75-rows.json
python tools/rl_sample_efficiency_audit.py /tmp/x75-rows.json /tmp/x75-report.json
python -c 'import base64,gzip,sys;sys.stdout.buffer.write(gzip.decompress(base64.b64decode(open("runs/X75-dev-001/rows.json.gz.b64").read())))' > /tmp/x75-restored.json
cmp /tmp/x75-rows.json /tmp/x75-restored.json
cmp /tmp/x75-report.json runs/X75-dev-001/report.json
```

384 policy rows, 98,304 independently replayed rollouts, six corrupted controls rejected. Forward float evaluation and independent rational recursion agree, including oracle bound; training cost fields checked for consistency, not independently re-trained. Frozen archive repeated byte-identically, SHA-256 b6a674e1c25b2ea7c843e09617feda89fb2451468b546d9b95865c0af6a4e308. Timing separate: 0.561 s candidate, 0.383 s audit, cumulative child peak 10,240 KiB. No actual energy, external task result or human replication.

Registered [protocol](../../docs/rl-sample-efficiency-proving-ground.md), commit 11189fc7a5b1f6cebc7fe41d7a656065e6a0475e; candidate and audit frozen at 63dbe5709250e98b453daf13b2dc89cdab996459.
