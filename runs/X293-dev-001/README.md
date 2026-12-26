# X293: source-grounded mutation proposals with prior state

Frozen commit `ebf437dcfb90d4ebc23b1a6c5ee2236adf00f9f7`. [Protocol](../../docs/sgd-model-mutation-rerank.md).

Original SGD pinned fresh test shards 007–009, disjoint from X291/X292 test dialogues and X292 training. Known active service and intent; no supplied gold span or candidate injection. Paired context vs context plus oracle prior annotated state, original and reversed options. A HOLD covers unchanged and unsupported mutation classes; it is not evidence that nothing changed.
Full census 1982; pre-admitted {'supported': 347, 'unchanged': 642, 'unsupported': 985}. Hash-stratified sample 8 supported, 4 unchanged, 4 unsupported, 16 distinct dialogues. Candidate support ceiling 7/8; candidate scoring frozen to X292 re-fit SHA256 fe87aed188dd5f9e95b9d6ea1f8054543950fd74f713674236c2e4e4e2164c25. Candidate preparation CPU 10.258 s, shared setup, not included in per-model process times.

| Policy | Correct /16 | Correct supported /8 | Wrong releases /16 | Held /16 |
|---|---:|---:|---:|---:|
| hold | 8 | 0 | 0 | 16 |
| factorized | 4 | 4 | 12 | 0 |
| novel_value | 4 | 4 | 12 | 0 |

| Model / arm | Correct /16 | Correct supported /8 | Wrong releases | Holds | Restricted exact /32 | Raw exact /32 | Raw invalid /32 | CPU s | Wall s | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 context | 8 | 0 | 0 | 16 | 13 | 13 | 0 | 373.004 | 63.355 | 5,068 |
| dory1 state | 8 | 0 | 0 | 16 | 16 | 16 | 0 | 444.026 | 75.575 | 6,254 |
| inkling3 context | 11 | 4 | 1 | 11 | 15 | 15 | 0 | 1869.215 | 336.727 | 5,318 |
| inkling3 state | 11 | 3 | 0 | 13 | 13 | 13 | 0 | 2202.631 | 393.801 | 6,972 |

- dory1: paired gains 0, regressions 0; gate **False** ({'supported': False, 'zero_wrong': True, 'net_gain': False, 'regressions': True, 'beats_zero_wrong': False}); whole CPU 820.951 s, wall 141.849 s, peak RSS 3,270,044 KiB.
  - context: 7 explicit both-order holds, 9 order disagreements. Per stratum: supported 0/8 correct, 0 wrong releases, unchanged 4/4 correct, 0 wrong releases, unsupported 4/4 correct, 0 wrong releases.
  - state: 9 explicit both-order holds, 7 order disagreements. Per stratum: supported 0/8 correct, 0 wrong releases, unchanged 4/4 correct, 0 wrong releases, unsupported 4/4 correct, 0 wrong releases.
- inkling3: paired gains 1, regressions 1; gate **False** ({'supported': False, 'zero_wrong': True, 'net_gain': False, 'regressions': True, 'beats_zero_wrong': True}); whole CPU 4077.485 s, wall 736.170 s, peak RSS 7,484,404 KiB.
  - context: 0 explicit both-order holds, 11 order disagreements. Per stratum: supported 4/8 correct, 0 wrong releases, unchanged 4/4 correct, 0 wrong releases, unsupported 3/4 correct, 1 wrong releases.
  - state: 0 explicit both-order holds, 13 order disagreements. Per stratum: supported 3/8 correct, 0 wrong releases, unchanged 4/4 correct, 0 wrong releases, unsupported 4/4 correct, 0 wrong releases.

Agreement is a selective proposal policy, not authority. Correct HOLD can reflect disagreement rather than recognizing an unsupported mutation. Sample is deliberately stratified only 16; results cannot generalize to full dialogue state tracking, safe memory updates, or all models. Prior state is externally annotated; rolling model errors not evaluated. X294 separately tests learned proposal admission and X295 tests accumulated state drift. No writes, tool executions, paid compute or power.

Independent audit checks source split disjointness, backward state reconstruction, exact X292 refit hash, candidate provenance and both order prompt hashes, all completed first-token receipts, and seven negative controls. Reconstruct inputs using `tools.x293_mutation_model.prepare(train,source,out)` on pinned sources, copy raw TSV/process receipts and run `python -m tools.x293_mutation_model_audit --train /tmp/sgd-train-x292 --source /tmp/sgd-x293 --prev1 /tmp/sgd-pinned/test --prev2 /tmp/sgd-fresh --output /tmp/x293`. Raw input text, model logs, binaries and weights omitted.
