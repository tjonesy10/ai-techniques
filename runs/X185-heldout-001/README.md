# X185: exact train-frequency physical packing and hot page pinning

[Registered protocol](../../docs/learned-table-frequency-packing-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). Reused the four frozen trained X184 checkpoints, new seventh disjoint 48 WikiText windows, batch1/6, reversed order seed347. Identity shared/packed page layout (64 LRU pages) vs train-only frequency order (56 pages +32 KiB uint16 inverse map) vs frequency order with 28 pinned pages and 28 LRU pages +map. All persistent cache+map budgets 256 KiB; prewarm reads counted. No learning weight change. Frequency order from pinned train token pair census and deterministic start-sentinel counts. Preparation ~0.44–0.55s/checkpoint, exact physical row permutation, original logical index and learned values. Actual async virtual block reads and true text-network forward.

**All 48 configurations and 147,456 scored tokens retain bit-exact resident logits (zero max delta); six corruptions rejected, exact reverse output. Neither frequency LRU nor pinned passes any of four combined resource gates (0/4 each; 0/2 repeats each).** Frequency sorting yields modest but consistent page-read reductions; static pinning reads fewer pages, not always faster in actual wall time.

| Architecture / policy | Batch1 direct reads incl prewarm | Batch6 direct reads incl prewarm | Batch1 median ms seeds347/349 |
|---|---:|---:|---:|
| Shared resident | 0 | 0 | .886 / .793 |
| Shared identity LRU | 1,715 | 1,127 | 5.748 / 5.886 |
| Shared frequency LRU | 1,547 (-9.8%) | 985 (-12.6%) | 5.532 / 5.472 |
| Shared frequency pinned | 1,372 (-20.0%) | 931 (-17.4%) | 5.212 / 4.893 |
| Separate packed resident | 0 | 0 | 1.005 / 1.060 |
| Separate packed identity LRU | 2,393 | 1,950 | 7.777 / 7.634 |
| Separate packed frequency LRU | 2,296 (-4.1%) | 1,894 (-2.9%) | 7.536 / 7.116 |
| Separate packed frequency pinned | 2,182 (-8.8%) | 1,772 (-9.1%) | 6.676 / 7.413 |

The shared pinned batch1 read gate exactly meets 20%, but batch6 misses and only one seed reaches the registered time improvement. Packed separate frequency saves little relative to already packed identity. Pinned batch6 seed349 timing spikes to 98.3ms vs 30.35ms comparator despite fewer reads, highlighting virtual-device/host variability. Reverse separate frequency was ~0.6% slower batch1; no stable 15% improvement. Peak payload bounds remain slightly below identity with the map included, by 0.8–1.5% on maximum ratios; shared batch6 bound improves from 1,056 to 932 KiB, separate from 1,368 to 1,320 KiB. Still several times slower than the resident model on small tables. Prewarm 4.4–19.9ms incl 28 actual reads; persistent hotness decisions not free. Audit tracks prewarm, full setup, elapsed, p90, RSS, all physical row identities and exact output; 60,463 direct reads inclusive of prewarm (247,656,448 virtual block bytes). No actual GPU, physical NVMe or energy claim. Numeric data not exported publicly; only audit and hashes.

**Decision:** compact static frequency packing is worth considering only when constrained by much larger tables, but this simple ranking/pin scheme is not a good general replacement for resident small tables. A next design would predict frequent **co-occurrences** or page reuse, not just individual row counts, and test budget-dependent caching on genuinely large engines. For now return to verified world-model learning rather than continue tuning this same small-table workload.

[Aggregate audit](audit.json) · [training-only preparation receipts](preparation/) · [local receipt digests](local-receipt-digests.json). Reproduce using local X184 closures: `python -m tools.x185_prepare SOURCE MANIFEST CHECKPOINT PREPARED`; `python -m tools.x185_serve SOURCE MANIFEST CHECKPOINT PREPARED OUTPUT POLICY BATCH`, policies resident/identity/frequency/pinned, batch1/6 and seed347 reverse; `python -m tools.x185_audit SOURCE MANIFEST CHECKPOINT_ROOT PREPARED_ROOT RESULT_ROOT AUDIT_JSON`.
