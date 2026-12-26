# X146: earliest-reader deadline can hurt a packed table

**Negative gate for this deadline cache partition.** Trace simulation on six real X143 text token histories; all three layouts return identical 64-byte per-site rows and use the same 4 KiB cache, 18 configurations (three layouts × three batch sizes × two modeled device counts), six policies, warmup and two held-out phases. Rows generated deterministically by address and site; schema/layout proxy only, not learned table sharing. All timing comparisons below are **simulated** fixed service assumptions, not observed SSD or GPU performance.

Mean exposed stall (ms) across equally weighted held-out strata:

| Policy | Separate rows | Fully packed | Early separate + middle/deep packed |
|---|---:|---:|---:|
| No cache / EDF | 1.667 | 2.135 | 1.824 |
| Global LRU / EDF | 1.661 | 2.127 | 1.818 |
| Static warmup hotness / EDF | 1.584 | 2.059 | 1.733 |
| Deadline-partitioned LRU / EDF | 1.647 | 2.127 | 1.805 |

0/36 registered deadline partition gates pass. Across layouts, global LRU logical hit rate <0.5%; static warmup frequency manages ~3.4% on these traces and reduces disk traffic. Static setup bytes are charged separately at the first held-out step, without modeled setup stall. Separate records with global LRU transfer 7,432,448 B; fully packed 7,433,472 B; grouped 7,432,448 B across the pooled test configurations. All layouts use the same total logical table (1,572,864 B). Fully packed reduces number of physical records but advances late slices to early deadlines; exposed stall is higher under these assumptions despite fewer physical reads. Grouping provides an intermediate tradeoff here. Real SSD IOPS, multi-request overlap and cache behavior might change the result.

**Important control flaw retained:** FIFO modeled lexicographic record IDs, whose prefixes already encode earliest site, so FIFO and EDF happen to be identical in these layouts. This comparison gives no evidence for or against EDF versus genuine arrival-order or random dispatch; test a new trace with different actual issue orders, larger cache, session revisit and calibrated distributions before making a serving recommendation. Warmup/stable/shifted ranges follow registered indices; shifts can overlap a few source tokens, so they are not wholly independent corpora. No tuning of sizes or cache allocation after held-out evaluation.

Independent audit replays 324 phase receipts (82,944 policy-step records), list-based independent cache and per-device queue events, exact per-logical-slice values, budget census, six corruptions; all exact, no invalid rows or cache overflows. Actual CPU simulation 11.169s peak 35,800 KiB; independent replay 12.716s peak 36,564 KiB; repeat 10.722s and byte-identical receipt SHA256 `e8ea79e5d39c4f39eeb06182ad5389d2f32470e4b9917b1abcef86b9a1164249`. [Full simulated metrics and gates](summary.json).

```sh
python -m tools.x146_run X143_CASES /tmp/x146-out
python -m tools.x146_audit X143_CASES /tmp/x146-out/receipt.jsonl
python -m tools.x146_run X143_CASES /tmp/x146-repeat
sha256sum /tmp/x146-{out,repeat}/receipt.jsonl
```

[Preregistered protocol](../../docs/deadline-tiering-protocol.md). No model serving, GPU, energy, dollar cost or physical device benchmark. Next, realistic recurrent sessions and measured disk read distribution with shuffled arrival order; do not implement hardware placement solely from nominal times.
