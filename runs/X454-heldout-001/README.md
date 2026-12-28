# X454: new Spider database schema report transfer

[Frozen protocol](../../docs/persistent-worker-spider-transfer.md), [registration](preregistration.json), [freeze](freeze), [start](start), [end](end).

Five of six gates, not full adoption. On 53 new lab cases from Spider train_spider, with all Spider dev DBs excluded, the mixed-cell typed views support 51 (96.2%, passes 90%); top1 37/53 (69.8%), top5 46/53 (86.8%, passes 80%). Two SUM cases, both supported/top5, fall short of the frozen minimum ten; COUNT 49/51 supported and 44/51 top5. Five simulated corrections beyond top5. Of 108 grammar matches, 49 excluded by split/duplicate table-operation or cap, six noninteger/null response; 53 eligible. All 102 actual SQL reports match the independently executed original DB SQL, including equal-valued second revisions. All old receipts held, none and altered signatures held, replays matched. Three corrupted audit rows rejected; exact repeated trace hash cb376b873a8af1b0c75a91e8d257545db819119e91e7d1fc11e1453639151e7e.

5.253 wall, 5.244 CPU seconds, peak 216,320 KiB RSS; repeat 4.747 wall, 4.742 CPU, same cumulative high-water. Includes archive read/decompression, candidate generation, local DB/SQL/receipt verification, not source download or precheck. No model or real human. SQL annotations are simulated trusted intent; candidate ranks are not autonomous acceptance. Different, nonmatched cohorts from X453; no causal comparison or universal language claim.

## Error analysis

The two coverage failures have different causes: index 6809 query catalog exceeds the 100k resource bound; index 5209 asks for a legitimate zero-count predicate whose literal is absent from the table. An observed-values-only pool cannot propose the latter even though a valid typed correction could express it. Do not "fix" absence by hallucinating an observed record. Next use explicit user-supplied literal candidates with typed ambiguity and confirmation, and a bounded factored filter/measure ranking rather than multiplying every literal by every measure. Five top-five misses (indices 580, 4096, 4532, 2365, 2133) reflect paraphrases, abbreviations, or encoded categorical values not direct literal matches. Source schema documentation and explicit, source-bound enum/alias definitions should be considered before model ranking; no guessed code equivalence. These are retrospective diagnostics only, no threshold changes. The SUM evidence remains inadequate; find a source with more qualifying arithmetic or extend the scoped grammar in a separately registered protocol.

Reproduce with the [pinned archive](https://huggingface.co/datasets/HAL-9001/spider-databases/resolve/4a01bbac6520cd35b216db9e1724e5e1ada60aa4/spider_data.zip), SHA256 00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b.

```sh
python3 -m tools.x454_spider_reports /tmp/x454/spider.zip /tmp/x454-replay
```

[Metrics](metrics.json), [receipts](receipts.json). No raw questions or database rows redistributed.

Validation: 456 regression tests (455 pass, one skip); corpus, preregistration, dataset resources, links and git diff checks pass. Derived findings/frontier/site regenerated.
