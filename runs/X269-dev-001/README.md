# X269: memory horizon versus world revision

**All registered development gates passed.** A frozen stationary occupancy controller benefits substantially from older facts on revisiting paths. But shortening its memory does not make changing-world claims safe. Explicit global revision notices eliminate stale predictions on this constructed workload while retaining most of the coverage.

Each regime contains 32 deterministic seeds × 128 transitions, 16,384 scored wall bits. The same observation and action stream within each regime is used by every controller.

| Stationary maps | Current | Last four | All | Revision-aware |
|---|---:|---:|---:|---:|
| Correct known bits | 7,636 | 12,131 | 14,883 | 14,883 |
| Incorrect bits | 0 | 0 | 0 | 0 |
| Known coverage | 46.61% | 74.04% | 90.84% | 90.84% |
| Complete exact sets | 1,180 | 2,235 | 3,343 | 3,343 |
| Peak distinct cell facts | 5 | 14 | 74 | 74 |

| Maps with three unobserved eight-cell edits | Current | Last four | All | Revision-aware |
|---|---:|---:|---:|---:|
| Correct known bits | 8,275 | 12,475 | 14,840 | 13,790 |
| Incorrect bits | 0 | 13 | 96 | 0 |
| Known coverage (correct or wrong) | 50.51% | 76.22% | 91.16% | 84.17% |
| Complete exact sets | 1,393 | 2,414 | 3,294 | 2,906 |
| Peak distinct cell facts | 5 | 14 | 71 | 42 |

Stationary all-history coverage exceeds last-four by 16.80 percentage points and wins on all 32 seeds; 2,752 known bits rely on an observation at least four steps old. There are 3,294 stationary and 3,322 changing-map transitions to already visited poses (blocked moves included). On changing maps no-revision all-history asserts 96 wrong bits across 29 seeds; last-four still asserts 13 wrong bits across 11 seeds. A global revision notice prevents those errors at the cost of 1,146 fewer issued assertions than all-history (1,050 fewer correct). It improves on current-only by 33.66 points with no wrong bit. No unannounced-drift method is shown safe beyond current observation.

All 32,768 position receipts and 131,072 wall-bit receipts matched a separate direct reverse-history scan. The scan shares the authored fixture generator/direction conventions with the candidates, not their cache-update code. It checks both provenance time and truth. Five deliberate corruptions rejected; two repeated runs byte-identical. CPU totals (fixture generation, candidate, serialization, process CPU, not inference): current .08414s, four .07327s, all .05997s, revision-aware .06757s; peak RSS 18,048/18,304/18,688/18,688 KiB. Subsecond timings are noisy and do not establish speedup. Peak cell entries exclude observation deque for bounded-history arms and output receipts; process RSS includes these. No watts, energy, training, actual model, or real-world actions.

## Implication for memory architecture

Keep old observations for provenance, but make their operational eligibility conditional on a known valid world revision. A short history and a confidence score do not themselves guarantee freshness. Under a truly unknown transition, a declared revision mechanism is unavailable; test when diagnostic updates can justify selective fact invalidation without global resets. This fixture has explicit positional semantics and privileged epoch notification, so it cannot show that a model can infer state or detect a change. X268's real-source next-steps remain open (one-step comparison on source trajectories, distinct external revisiting tasks). Do not claim a full PatchWorld reproduction or general perfect memory.

[Registered design](../../docs/patchworld-memory-horizon-protocol.md). Local protocol and code freeze occurred before execution (see run ledger); identical tree publication followed execution. Run the four modes and independent checker, compare repeated receipts:
```sh
for mode in current four all epoch; do
    python -m tools.x269_memory_horizon "$mode" "$mode.json"
done
python -m tools.x269_memory_audit current.json four.json all.json epoch.json
python -m tools.x269_memory_horizon all all.repeat.json
python -m tools.x269_memory_horizon epoch epoch.repeat.json
cmp all.json all.repeat.json
cmp epoch.json epoch.repeat.json
```
