# X76: offline RL model assumptions and logged support

## Results

Eight-seed mean exact goal success (%); same observations per learned policy. Indexed empirical and batch fitted Q produced identical policies on all 96 shared logs. Fixed shortcut always 27.46% on S, 2.70% on V.

| Mix | Logging | Transitions | Safe | Pooled | Phase | Indexed/batch | Indexed min 3 | Q 1 pass | Q 8 passes | Oracle |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S | biased | 128 | 85.20 | 60.70 | 65.70 | 73.86 | 83.13 | 82.86 | 79.96 | 90.79 |
| S | biased | 512 | 85.20 | 74.21 | 73.91 | 72.27 | 78.19 | 87.60 | 82.16 | 90.79 |
| S | biased | 2048 | 85.20 | 90.64 | 87.78 | 82.43 | 85.07 | 87.95 | 83.04 | 90.79 |
| S | random | 128 | 85.20 | 86.28 | 78.51 | 78.09 | 54.54 | 44.37 | 51.67 | 90.79 |
| S | random | 512 | 85.20 | 90.05 | 84.76 | 81.74 | 70.43 | 54.14 | 74.29 | 90.79 |
| S | random | 2048 | 85.20 | 90.79 | 88.57 | 85.82 | 79.98 | 65.44 | 85.98 | 90.79 |
| V | biased | 128 | 42.52 | 71.34 | 70.05 | 66.23 | 45.90 | 59.24 | 70.69 | 96.11 |
| V | biased | 512 | 42.52 | 76.42 | 82.70 | 77.06 | 62.80 | 81.66 | 87.27 | 96.11 |
| V | biased | 2048 | 42.52 | 92.19 | 94.93 | 90.77 | 85.91 | 89.59 | 90.92 | 96.11 |
| V | random | 128 | 42.52 | 74.99 | 74.14 | 64.49 | 28.41 | 30.15 | 59.67 | 96.11 |
| V | random | 512 | 42.52 | 81.43 | 92.86 | 92.25 | 76.54 | 60.21 | 89.32 | 96.11 |
| V | random | 2048 | 42.52 | 74.62 | 95.41 | 94.49 | 93.74 | 91.23 | 93.40 | 96.11 |

Pooling stationary transitions is useful when the stationary assumption is right. On S with random logs, 2,048 observations suffice to reach the 90.79% oracle with pooling. On V, where transition probabilities depend on time remaining, pooled accuracy falls from 81.43% at 512 transitions to 74.62% at 2,048, despite more experience. Phase-aware learning reaches 95.41%, and exact time-indexed learning 94.49%, against 96.11% oracle. The phase boundary was supplied rather than discovered. With biased logging the ranking changes: V at 512 samples, Q replay eight passes wins at 87.27% vs phase 82.70%. The three-observation cutoff frequently harms success.

A model is not automatically superior to model-free backups. For a fixed grouping of logged (h,s,a) transitions, sum of next-state values divided by sample count equals sum of empirical transition frequencies times those values. Applying that identity at all h proves equality by induction, given identical terminal values, unseen-action handling and ties. The independent rational verifier reconstructs both from the logs. Batch Q (0.0110s training CPU) was about twice as fast as indexed empirical model (0.0220s) on this implementation, not a general speed claim. Q8 reads eight times as many records as Q1 and costs 0.1569s vs 0.0203s. Actual whole candidate wall time 0.628s, audit 2.489s, peak cumulative child RSS 25,420 KiB; see timing file.

Even a successful policy can choose actions absent from the exact time-indexed log. On V random at 2,048 samples, phase-aware policy encounters at least one such action in 49/1,024 evaluated episodes, indexed in 17, oracle in 55. The event is not a failure, nor a license to execute an action; the supplied model structure shares information across time. No unsupported-action authorization inferred.

## Reproduce

```sh
python tools/offline_rl_structure.py /tmp/x76-rows.json
python tools/offline_rl_structure_audit.py /tmp/x76-rows.json /tmp/x76-report.json
python -c 'import base64,gzip,sys;sys.stdout.buffer.write(gzip.decompress(base64.b64decode(open("runs/X76-dev-001/rows.json.gz.b64").read())))' > /tmp/x76-restored.json
cmp /tmp/x76-rows.json /tmp/x76-restored.json
cmp /tmp/x76-report.json runs/X76-dev-001/report.json
```

96 unique shared logs, 86,016 transitions, 960 policies, 122,880 rollouts, 96 paired equivalence checks, seven corrupt controls rejected. Independent log and rational model reconstruction, separate rollout simulation, byte-identical repeat. Q replay training not independently reproduced. Raw rows SHA-256 5e11b401b573c611aa54450ff67d5006f647ba1bba15454f1e9316bba3fdf3fe. Registered protocol e2cec9164b237ca1b7011de1eebbb85645b4d793, frozen implementation da68175d1531be94abed964e2634598511b3f775. No outside data, human replication, neural networks, real drift, power or general RL superiority claims.

Next: shift from tiny authored navigation tasks to a new workload or study other RL families with primary papers and matched-cost evaluation. For world model/continual learning integration, discover and test structural partitions rather than supply them, and compare a simple change-point or model-selection baseline.
