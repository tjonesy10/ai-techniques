# X385: Chronological fact consolidation on MemoryAgentBench

**5/6 gates; do not adopt projection on speed grounds at this workload.** The latest-fact rule, not indexing, supplies the accuracy gain.

| Arm | Exact / 286 | Proposals | JSON bytes incl. null | CPU s |
|---|---:|---:|---:|---:|
| First | 87 | 263 | 25,943 | 0.06205 |
| Reverse scan | 256 | 263 | 26,165 | 0.05726 |
| Latest projection | 256 | 263 | 26,165 | 0.18027 |

Latest variants answer 89.5% of all eligible questions, with 7 wrong proposals and 23 abstentions. Matched packets 286/286. Index build 0.17681 seconds across three histories (2,310, 4,580, 18,332 observations), dominates the projected query cost. Per-arm CPU excludes shared parsing and acquisition, not a whole-system timing. Scoring process peak RSS 123,052 KiB; audit 125,032 KiB, audit CPU 0.920s. Independent judge checked 789 non-null packets and rejected wrong answer, wrong ID and stale competing fact; full receipt set 858, including nulls. Gold answer scoring is strict normalized equality; proof of chronological source extraction does not guarantee actual gold correctness.

Frozen [protocol](../../docs/fact-consolidation-projection.md) and [source manifest](../../benchmarks/memoryagentbench/x385-source.json). Freeze: 3fb8f58a886fb04f6c0d8500a83cdc98935d766c. 300 single-hop probes; 14 repeated exact queries excluded across development/prior rows. Source facts overlap substantially, so this is not an independent fact transfer nor open-ended natural language. No multi-hop scoring performed. Public synthetic records are not real world facts. No power or dollars estimated.

Reproduce with pinned parquet from manifest and commands in run ledger. Receipt digests retain source coordinates without redistributing full facts or query text. Independent score uses publisher gold, not candidate-generated labels. Next: compare a cheaper prefix index built only for supported query keys, and a streaming multi-hop program that can follow revised links without a fixed latest-fact oracle; freeze separate experiment before scoring. For the observed query count, reverse scan is the default cheap baseline.
