# X59 / RUN-X59-dev-001 — count real search checks, not assumed work credits

Protocol: [X59](../../docs/step-budget-proving-ground.md). Registered `21c535d1ac2a28b7bb1528ae5b3133ce1f5afe68`; frozen implementation `d76df8f6fa98c0e964e94df3186bc4b74475c309`. No model, external provider, energy or paid resources. Each task uses enumerative subset search; this is deliberately a resource-accounting experiment, not a claim that enumeration beats bitset DP. All runs used the same two seeded job lists and root/team limits (6000/3600 actual candidate-check permits). A terminal unsatisfiable answer requires all 1024 candidate checks; independent DP verifies it.

| Mix | Faults | Policy | Completed /24 | Witness / unsat | Actual checks | Charged | Permits | Elapsed ms |
|---|---|---|---:|---:|---:|---:|---:|---:|
| easy-heavy | none | whole-retain | 5 | 4 / 1 | 1799 | 5120 | 5 | 9.34 |
| easy-heavy | none | whole-settle | 18 | 15 / 3 | 5099 | 5099 | 18 | 9.67 |
| easy-heavy | none | chunk32 | 19 | 16 / 3 | 6000 | 6000 | 193 | 51.45 |
| easy-heavy | none | chunk128 | 19 | 16 / 3 | 6000 | 6000 | 55 | 24.10 |
| easy-heavy | two | whole-retain | 3 | 2 / 1 | 2038 | 5120 | 5 | 99.67 |
| easy-heavy | two | whole-settle | 13 | 11 / 2 | 4281 | 5850 | 15 | 82.39 |
| easy-heavy | two | chunk32 | 19 | 16 / 3 | 5968 | 6000 | 193 | 120.34 |
| easy-heavy | two | chunk128 | 19 | 16 / 3 | 5872 | 6000 | 55 | 89.34 |
| hard-heavy | none | whole-retain | 5 | 1 / 4 | 4318 | 5120 | 5 | 7.86 |
| hard-heavy | none | whole-settle | 6 | 1 / 5 | 5342 | 5342 | 6 | 7.92 |
| hard-heavy | none | chunk32 | 6 | 1 / 5 | 6000 | 6000 | 188 | 56.79 |
| hard-heavy | none | chunk128 | 6 | 1 / 5 | 6000 | 6000 | 48 | 17.74 |
| hard-heavy | two | whole-retain | 3 | 0 / 3 | 4096 | 5120 | 5 | 76.41 |
| hard-heavy | two | whole-settle | 3 | 0 / 3 | 4096 | 5120 | 5 | 76.66 |
| hard-heavy | two | chunk32 | 6 | 1 / 5 | 5968 | 6000 | 188 | 129.13 |
| hard-heavy | two | chunk128 | 6 | 1 / 5 | 5872 | 6000 | 48 | 84.65 |

**Results:** all 16 cases, 1,032 permits and 16 actual subprocess exits passed the independent audit. No charged root/team overrun, no actual check exceeding charge, no incorrect final result. Seven corrupt reports rejected; three unit tests pass (one pending permit across two threads, invalid receipt rollback and root headroom). With injected crashes, 128-check chunking completed six more easy-heavy tasks and three more hard-heavy than trusted whole-job settlement. Clean hard-heavy: equal completion, chunking consumes an extra 658 checks and takes longer; partial work is not a completed job. 32-check granularity provides no throughput gain over 128 in these cases and requires substantially more transactions. A lost pre-execution permit leaves 128 charged-but-unused checks (or 32); the compute-then-exit fault can repeat completed-but-uncommitted checks, never for free. Fault observations emitted to the parent are audit evidence, not settlement receipts.

**Limitations:** only one workload, two correlated generated mixes, single pass per policy; elapsed includes DB setup and fault subprocesses, no cold/warm distribution or CPU telemetry. One worker per job, trusted local dispatcher and integrity of SQLite; no lease recovery or proof of stopped external worker. Receipt bounds are checked, but actual work count is trusted and correctness is independently verified after evaluation, not automatically authorized for external actions. The settlement policy is a trusted parameter rather than an immutable permit field, so future untrusted interface must bind it. No guarantee of a fixed number of CPU cycles, dollars or watts. Use a workload-specific efficient solver, not exhaustive enumeration, if possible. Next: integrate calibrated quantum selection/fair scheduling with typed checked releases, expensive solver steps and measured overhead; bind immutable policy/task version before multi-worker use.

## Reproduction

```sh
python3 -m benchmarks.step_budget.evaluate /tmp/x59-report.json
python3 -m benchmarks.step_budget.verify /tmp/x59-report.json /tmp/x59-verification.json
python3 -m unittest benchmarks.step_budget.test_step_budget -v
base64 -d runs/X59-dev-001/report.gz.b64 | gzip -d > /tmp/x59-original.json
sha256sum /tmp/x59-original.json
python3 -m benchmarks.step_budget.verify /tmp/x59-original.json /tmp/x59-original-verification.json
```

Original uncompressed SHA-256: `fb5c987178b3b813f9b640a6a6dc32d2151d27303246f72e3a49f4d07aca80b7`. Archive was restored byte-for-byte and reverified. Interpreter 3.12.16 (main, Dec  8 2026, 22:30:23) [Clang 23.1.3 ]; Linux-6.18.64-x86_64-with-glibc2.41. Timings vary across runs.
