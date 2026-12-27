# X386: Multi-hop chronological memory

**5/6 gates; reject end-to-end adoption.** The revision policy remains useful, but the fixed semantic compiler does not generalize to larger histories.

| Method | Correct / 274 | Proposals | Serialized bytes incl null | CPU seconds |
|---|---:|---:|---:|---:|
| First | 0 | 87 | 30,040 | 0.26626 |
| Reverse | 54 | 86 | 28,120 | 0.25872 |
| Lazy memo | 54 | 86 | 28,120 | 0.25503 |
| Full index | 54 | 86 | 28,120 | 0.24520 |

All three latest arms emit identical packets across 274 queries. 144 compile; 86 complete chains, 54 exact answers, 32 wrong, 188 null (including 130 uncompiled and 58 incomplete). Development score 70/100 versus held-out 54/274, not independent source facts. Gold evaluation is exact normalized publisher agreement, not proof of true facts; these are intentionally synthetic conflicting facts. A valid source chain is not proof of correct question interpretation. 345 emitted packets independently checked, 3 corruption types rejected, 1,096 receipts. 

All arm times include common parse/anchor set construction (0.20587s), plus compile and search; projection includes index build. No download or audit in arm time. Audit 0.686s, scoring RSS 128,216 KiB, verifier 128,308 KiB, not per-arm RAM. Full projection was fastest descriptively; memo meets tolerance but does not justify new complexity. No watts or paid cost inferred.

[Protocol](../../docs/multihop-chronological-memory.md), [pinned source](../../benchmarks/memoryagentbench/x385-source.json); physical rows 1–3, 26 repeated exact questions excluded. Freeze 6f3a9bf9a6331e5ff5c397b076a4404d67e4c255. Public source overlaps X385, all multi-hop rows now development. Receipt digests do not redistribute source facts or questions. No held-out retuning. Next: independently test language-to-typed-chain interpretation (not another lookup optimization), with an independent source/answer evaluator and fresh question distribution. Test deterministic cue parser against small-model structured relation proposals and abstention, using development only for prompt design.
