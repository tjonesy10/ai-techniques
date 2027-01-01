# X619 — complete observed history has a low empirical ceiling

[Preregistered protocol and implementation](https://github.com/tjonesy10/ai-techniques/commit/aaea5c3150c0fb5af77d50efc18a06ab3b10a245), [protocol](../../docs/trace-led-history-diagnostic.md), [receipt](receipt.json), [source replay](source_replay.json).

Source: [BPI Challenge 2019, CC BY 4.0](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1). The official archive, chronology/cohort receipts and X617 fit sequence digest replay exactly. Six integrity gates passed. X618 fit-only partitions match 179,496 base, 52,060 unused proposal and 24,561 calibration pairs from 14,347, 4,173 and 2,070 documents, respectively. Neither repair nor assessment activity sequences were captured; full structural census parses fields for validation, not modeling. All 24,561 recurrent count states independently recomputed.

| Representation | Correct (24,561) | Supported | Empirical modal ceiling | Minimum sample conflicts | Base keys |
|---|---:|---:|---:|---:|---:|
| Suffix 3 | 18,952 | 24,411 | 19,070 | 5,491 | 629 |
| Suffix 6 | 18,997 | 24,076 | 19,215 | 5,346 | 2,127 |
| Exact full prefix | 18,996 | 24,029 | 19,226 | 5,335 | 2,524 |
| Counts + suffix 3 | 18,997 | 24,064 | 19,224 | 5,337 | 2,227 |

The best actual gain was 45 predictions, 0.183 percentage points, far below the 2 pp criterion. Full history with all observed event categories in this cohort still has at least 5,335 conflicting next-label positions for a deterministic mapping of prefix to predicted event. Its empirical modal ceiling is 78.28% **on this sample**, using the calibration labels themselves; it is not an attainable prospective score or a universal limit. Mixed classes contain 23,231 positions and 438 positions are singletons (versus 100 for suffix3). Extra state raises the empirical ceiling partly by fragmentation; it does not establish missing data as the sole cause or prove impossibility with other observations. The added feature is chronological history only, not timestamps, purchase metadata, cost, human intent or other context. No novel policy qualifies for prospective evaluation. Recurrent count keys grow with the observed activity categories (max 10 here, maximum observed prefix 36); no constant-memory or runtime speed claim.

All raw data, activity values, and learned tables remained ephemeral; aggregate only. 118.444 CPU seconds, 122.408 wall seconds, 323,680 KiB peak RSS, four synthetic regression tests. No paid calls, energy or neural inference. This is an intentionally retrospective fit calibration diagnostic following a negative result, not independent held-out validation.

```sh
python3 -m unittest discover -s tests -p test_x619_history_diagnostic.py -v
timeout 480s python3 tools/x619_history_diagnostic.py
```

Next: do not increase suffix depth further on this cohort. Investigate a fresh public source or independently documented as-of observables/conditional belief and abstention; static trace attributes may include future information, so require a separate availability audit. No assessment scoring until a policy and evaluation contract are frozen.
