# X515: external static dependency indexing through source churn and exits

**Five of six gates passed.** Correctness and actual process-exit recovery transfer to four real smolagents release snapshots; economic adoption does not. [Frozen protocol](../../docs/external-revision-import-recovery-protocol.md), [implementation](../../tools/x515_external_recovery.py), [raw result](result.json).

## Results

| Version interval | New module paths | Removed module paths | Changed shared files | Changed shared-target closures |
|---|---:|---:|---:|---:|
| 1.2.2 → 1.10.0 | 17 | 4 | 19 | 11 |
| 1.10.0 → 1.20.0 | 4 | 0 | 36 | 12 |
| 1.20.0 → 1.26.2 | 4 | 0 | 32 | 18 |

The first interval includes an actual renamed module and three deleted Python files. Four vintages contain 24, 37, 41, 45 source modules. Absolute and relative literal imports are resolved against each complete manifest. Cached syntax declarations contain no old module resolution.

| Arm | Parses | CPU pass 1 (s) | CPU pass 2 (s) | DB bytes |
|---|---:|---:|---:|---:|
| Direct | 147 | 0.6514 | 0.5245 | 131,072 |
| Durable | 136 | 0.6699 | 0.6370 | 229,376 |

Durable cache saves 11 parse calls (7.48%) but costs 2.85% and 21.45% more complete CPU, and 98,304 additional DB bytes. No economic adoption. This contrasts with X514's high source reuse and 58–65% savings. Both runs include archive subprocess, hashing, parsing, graph reconstruction and transactional writes; separately timed verification excluded from CPU. The observed regimes are not a calibrated universal threshold; the version cohorts differ in size and churn.

All 588 normal receipts exact across four streams; each stream rejected 187 stale prior-vintage receipts (12 of these targets no longer exist), retained historical receipts, held current in four ingestion gaps and rejected 735 one-field corruption controls. Independent audit shares CPython parsing but separately extracts relative/absolute declarations, resolves imports, and enumerates closure in the opposite direction. All output digests identical.

All nine actual subprocess exits produced expected exit codes. Each of six precommit exits left current held, no partially written cache or evidence, and historical snapshot intact. Three postcommit exits recovered already-completed requests without changes or duplicate receipts. All nine wrong-vintage requests held unchanged; all nine retries and second idempotent retries passed, with 675 current/historical receipts audited across nine histories. This is single-writer local SQLite process-exit recovery (not remote effects, hostile DB, power loss, live authorization, or general runtime import correctness).

## Decision and next step

Keep the safe revision-bound index contract and choose direct extraction for high churn. X514 and X515 justify an adaptive cost policy rather than permanent caching: use observed source hash reuse, actual parsing costs, cache overhead and a bounded retention policy. Test a prespecified policy against both direct and always-cache on a fresh finely spaced release/commit cohort with heterogeneous churn; avoid tuning on these two scored sets alone. For coding agents, the output is change-impact evidence, not permission to skip required tests. The parser excludes dynamic imports and runtime side effects, and graph receipt comparison is an offline audit.

Reproduce (source code read as data only):

```sh
git init /tmp/smolagents-index-source
git -C /tmp/smolagents-index-source remote add origin https://github.com/huggingface/smolagents.git
git -C /tmp/smolagents-index-source fetch --depth 1 origin refs/tags/v1.2.2 refs/tags/v1.10.0 refs/tags/v1.20.0 refs/tags/v1.26.2
python -m tools.x515_external_recovery /tmp/smolagents-index-source /tmp/x515-results.json
python -m unittest tests/test_x515_external_recovery.py -q
```

Publication verification: 4,453 ledger records, preregistrations, 61 pinned datasets, all internal links and diff checks valid; findings/frontier/site regenerated. Full pinned-dependency regression: 554 tests, 553 passed and one skipped. Targeted relative-rename contract test passed.
