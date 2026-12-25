# X60: budgeted multi-team search scheduling and checked release

[Protocol](../../docs/graph-scheduling-proving-ground.md); registered `ad18dd232fa5cdc0642445bf6c84285d85475467`, frozen implementation `cf3a69ac7d842207ce2b51a1203206c2e33853b3`. Two generated 24-job grids, 20x20, root 500/team 300 actual nonstale A-star expansions; same solver and quantum (16) in every policy. Path checked against registered map before atomic release, exact optimality verified offline via independent BFS. The permit binds policy, input digest, original epoch, checkpoint digest and quota; settlement does not accept a policy from the caller.

| Mix | Fault arm | Schedule | Released /24 | A/B | Median release charge | Charged/actual | Tranches | ms |
|---|---|---|---:|---:|---:|---:|---:|---:|
| easy | no | fifo | 24 | 12/12 | 264 | 497/497 | 45 | 34.47 |
| easy | no | rr | 24 | 12/12 | 147.5 | 497/497 | 45 | 31.66 |
| easy | no | shortest | 24 | 12/12 | 69 | 497/497 | 45 | 30.65 |
| easy | no | adaptive | 24 | 12/12 | 69 | 497/497 | 45 | 31.57 |
| easy | yes | fifo | 17 | 11/6 | 272 | 500/500 | 44 | 97.26 |
| easy | yes | rr | 19 | 11/8 | 174 | 500/500 | 45 | 75.84 |
| easy | yes | shortest | 18 | 11/7 | 82.5 | 500/489 | 46 | 61.01 |
| easy | yes | adaptive | 18 | 11/7 | 82.5 | 500/489 | 46 | 64.59 |
| hard | no | fifo | 14 | 7/7 | 219 | 500/500 | 38 | 28.74 |
| hard | no | rr | 11 | 6/5 | 315 | 500/500 | 37 | 27.81 |
| hard | no | shortest | 18 | 8/10 | 130 | 500/500 | 40 | 28.71 |
| hard | no | adaptive | 18 | 8/10 | 130 | 500/500 | 40 | 26.44 |
| hard | yes | fifo | 12 | 7/5 | 245.5 | 500/500 | 38 | 60.52 |
| hard | yes | rr | 8 | 5/3 | 285 | 500/500 | 37 | 77.89 |
| hard | yes | shortest | 15 | 8/7 | 145 | 500/487 | 39 | 59.70 |
| hard | yes | adaptive | 15 | 8/7 | 145 | 500/487 | 39 | 60.12 |

All 16 outcomes, 669 permits, eight deliberate actual subprocess exits and 279 releases independently verified. No root/team cap overrun, invalid path or stale release. Seven deliberate corruptions rejected; four new unit tests pass (mismatched receipt and changed policy, duplicate settle, revoked goal, invalid path, abandoned charge). Online validation confirms path feasibility; independent BFS scores optimality rather than pretending the path alone proves optimal. Faults retain the full reservation even if fewer expansions were actually performed. Revoked work may consume its current tranche, but cannot release or dispatch further.

**Scheduling result:** The shortest-first policy improves hard mix completions from 14 to 18 clean and 12 to 15 with faults versus FIFO. It also yields earlier completions (median charged units in table). Round-robin is better on the faulted easy mix (19 vs 18), but worse on hard mix (11/8 vs 18/15). Adaptive prioritization exactly reproduces shortest-first in this small test; complexity earns no improvement. Shortest-first increases minimum team releases on both hard arms vs FIFO, but not on easy fault arm; all four revocation IDs belong to B, so this is not a fairness verdict. The selected first job differs by scheduling policy, hence the crash affects different real work; fault results are paired by fault rule, not identical faulted job. No universal best policy.

**Limitations:** two authored distributions; one run per arm, no statistical independence, no actual multi-process scheduling except deliberate child crash; same epoch only and no reauthorization. Trusted local worker/DB; checkpoint integrity is bound at reserve, audit verifies actual execution; a malicious trusted worker could falsify count/checkpoint, and online path check cannot certify optimality. No lease fencing for remote workers, external effect, throughput SLA, energy, or currency. Scheduler overhead is included in wall elapsed but not the expansion unit. Next: test a workload with real changing arrivals/goal revisions and add cost/urgency fairness, integrate typed specialist work and authoritative feedback. Use a stronger exact baseline when one exists.

## Reproduce

```sh
python3 -m benchmarks.graph_schedule.evaluate /tmp/x60.json
python3 -m benchmarks.graph_schedule.verify /tmp/x60.json /tmp/x60-verify.json
python3 -m unittest benchmarks.graph_schedule.test_graph_schedule -v
cat runs/X60-dev-001/report.part*.gz.b64 | base64 -d | gzip -d > /tmp/x60-original.json
sha256sum /tmp/x60-original.json
python3 -m benchmarks.graph_schedule.verify /tmp/x60-original.json /tmp/x60-original-verify.json
```

Original expanded report SHA-256: `84c891fccae62d1b7330218b302a940ed4e028c6d9110123546b6b6e86f6141a`. Archive restored byte-for-byte and reverified. Environment: 3.12.16 (main, Dec  8 2026, 22:30:23) [Clang 23.1.3 ]; Linux-6.18.64-x86_64-with-glibc2.41. Timing is a local observation, not portable performance.

