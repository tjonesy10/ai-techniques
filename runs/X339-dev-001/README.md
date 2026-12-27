# X339: Pipeline search transfer on real text datasets

[Frozen protocol](../../docs/real-pipeline-transfer-protocol.md). Banking77 and CLINC OOS known-intent text only; 16 tasks, eight disjoint labels per task, 5,120 unique source texts, two datasets interleaved in pairs. Each task trains entirely fresh coefficients on 128 texts, selects against 64 development labels, then gates with 32 additional witness labels if eligible. Separate 96 withheld test texts determine each hidden score. No exact duplicate normalized texts; no raw source redistribution. Public benchmark exposure across lab history means not an officially blinded benchmark.

| Policy | Hidden transfer correct | Domain shift correct | Hidden good tasks | Work-row proxy | Full+screen fits | Good releases | False releases | Acquired witness labels |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| reset | 1362/1440 | 630/672 | 15/15 | 12,000 | 60+0 | 15 | 0 | 480 |
| guarded | 1365/1440 | 634/672 | 15/15 | 12,000 | 60+0 | 15 | 0 | 480 |
| screen | 1363/1440 | 632/672 | 15/15 | 10,080 | 30+120 | 15 | 0 | 480 |

Preregistered screen gates: 6/6; failures: none failed. Transfer only table; exhaustive warmup separately accounted in report and timings. Actual 294 classifier fits over 48 rows; proxy 38,784 source-row operations includes acquired witness labels; not FLOPs or energy. Screening candidates cost training time even if cheap in rows. Workflow learns selection only: each task refits classifier and vocabulary from current data; no model weight transfer.

Decision CPU including warmup (sklearn 1.6.1):

- reset: 0.756684s
- guarded: 0.897380s
- screen: 1.060595s

Elapsed 2.9306s, hidden scoring CPU 0.2071s. Deterministic audit recreates every row; deliberately modified score rejected. Known multiclass intent tasks, not OOS rejection, calibrated action authority or evidence of general continual learning. Witnesses are small and sample-induced error possible.

[Report](report.json) · [Audit](audit.json) · [Rows](rows.jsonl) · [Frozen manifest digest](manifest.sha256)
