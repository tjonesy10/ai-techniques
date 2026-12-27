# X370: Resolve revisions before traversing memory
[Protocol](../../docs/factconsolidation-current-closure-protocol.md) · [Pre-label evidence manifest](manifest.json) · [Report](report.json) · [Audit](audit.json) · [Timing](timings.json) · [Score hashes](receipts.json)
600 held-out length questions on MemoryAgentBench synthetic FactConsolidation (32K,64K,262K histories; 6K excluded development). **Reference-object evidence availability, not question-answer accuracy:** exact normalized answer alias anywhere in selected facts counts, even if no complete reasoning chain exists. Four frozen selectors, no label access during packet creation. All source-position packet digests fixed and committed before labels. No model inference.
| Source | Current first | Prior selection then refresh | Old | Current BM25 same record count | Anchor | Current bank ceiling |
|---|---:|---:|---:|---:|---:|---:|
| factconsolidation_mh_262k | 63/100 | 21/100 | 1/100 | 8/100 | 94/100 | 88/100 |
| factconsolidation_mh_32k | 80/100 | 19/100 | 0/100 | 6/100 | 92/100 | 96/100 |
| factconsolidation_mh_64k | 84/100 | 29/100 | 0/100 | 7/100 | 94/100 | 98/100 |
| factconsolidation_sh_262k | 91/100 | 92/100 | 26/100 | 91/100 | 96/100 | 96/100 |
| factconsolidation_sh_32k | 97/100 | 97/100 | 36/100 | 96/100 | 99/100 | 99/100 |
| factconsolidation_sh_64k | 94/100 | 94/100 | 36/100 | 94/100 | 97/100 | 98/100 |
| SH pooled | 282/300 | 283/300 | 98/300 | 281/300 | 292/300 | 293/300 |
| MH pooled | 227/300 | 69/300 | 1/300 | 21/300 | 280/300 | 282/300 |

Multi-hop availability 227/300 (75.67%) versus 69/300 (23.00%), +52.67 percentage points; matched-count BM25 21/300 (7.00%), +68.67 pp. Current 166 paired gains/8 losses vs prior-refresh, 207 gains/1 loss vs lexical. Current single-hop 282/300 vs refresh 283/300 and lexical 281/300. Current MH uses 1993 records, 121,177 rendered bytes vs prior refresh 2204, 141,511 bytes; lexical same count. No current stale records. 18 MH and 2 SH labels in old bank only, kept as misses; current bank ceiling is not a corrected score; missing aliases can result from literal parsing.
Parsing: 262k 18070/18332, 32k 2281/2310, 64k 4520/4580. Anchored 572/600. All six scorer gates {'anchors': True, 'mh_lexical': True, 'mh_refresh': True, 'no_stale': True, 'parse': True, 'sh': True}; independent auditor reconstructed 600 queries, 2,400 packets, three histories, corrupted packet rejected.
Prepare CPU 4.321s (load, parse, all selectors, packet output), score 2.449s, audit 12.969s. CPU for whole preparation, not attribution to one selector. Evidence JSONL original SHA256 ad45d5aece8ee9b22faaa50d19242c35385af1d2fd457ee73a5f748feea97212; per-question hashed outcome receipts in six sorted filenames concatenate exactly. No raw facts/questions/labels. Same narrow synthetic templates and overlapping entities across lengths; no claim of general or model answer accuracy. Next test freezes actual Dory/Inkling forced-choice reader on a small structural sample with current, prior-refresh, and no context. No source labels selected by former hits.
