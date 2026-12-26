# X270: real maze trajectories rarely need a long map history

**The registered long-history adoption gate fails on both fresh development cohorts.** The all-history map is sound, but the incremental benefits over four observations fall below 2 percentage points. The short cache is the preferred next baseline; do not discard raw observations needed for provenance.

Same source pinned in [protocol](../../docs/patchworld-external-horizon.md), disjoint layouts across source train, repair, select and test. All 260 trajectories included; repair has 40 trajectories in 20 layouts, not 40 independent maps; select has 20 trajectories in 20 layouts. Test is retrospective from X268, not new held-out evidence.

| Split (wall bits) | Current correct | Four correct | All correct | All vs four | Revisited predicted poses |
|---|---:|---:|---:|---:|---:|
| Test (9,480) | 2,370 (25.00%) | 2,805 (29.59%) | 2,877 (30.35%) | +0.76 pp | 0 |
| Repair (2,364) | 996 (42.13%) | 1,212 (51.27%) | 1,247 (52.75%) | +1.48 pp | 192 |
| Select (968) | 242 (25.00%) | 286 (29.55%) | 288 (29.75%) | +0.21 pp | 0 |

All 3,448 poses and terminal flags correct per arm; zero wrong claimed wall bits for every arm; all remaining bits unknown. Repair complete correct sets 135/182/192 (current/four/all), test and select zero. All-history reproduces X268 test 2,877 correct, but current observation alone explains 2,370 (82.38%) and four explains 2,805 (97.50%). The X269 synthetic long-horizon gain does not transfer at registered magnitude here. Four retains 97.19% of repair all-history correct bits and 99.31% of select ones. Repair passes +5pp vs current but misses +2pp vs four; select misses both increments. Neither cohort passes adoption. Older-than-four observations contribute 72/35/2 correct bits.

Independent alternate-parser history scan checked 10,344 position/terminal receipts and 38,436 wall bits; five deliberate corruptions rejected. All-history repeat byte-identical. Candidate and auditor share source admission and coordinate conventions, not cache implementation. All-history reconstructs history at each step rather than using X268 incremental cache, so timing is implementation-specific, not an optimal cache comparison. Peak cell entries current 5 / four 14 / all up to 57. CPU process and RSS in run ledger; subsecond measurements not speed guarantees. No actual model training/inference, wall power, or novel model-quality claims.

**Next:** focus on selective invalidation or a new external environment with repeated long-horizon state reuse, not resizing the window against these observed results. Distinguish cheap operational cache from exact archival retention. Current observation already determines next pose; the wall inference task remains partial coverage only.

## Reproduce

Download the four pinned files listed in protocol/code from the [author dataset](https://huggingface.co/datasets/HKBU-KnowComp/patchworld-trajectories/tree/a98456f1d6495246f2400933a827b56892183f02/patchworld/splits_v2/maze). All hashes checked in code. Run:

```sh
for mode in current four all; do
  python -m tools.x270_external_horizon /path/to/maze "$mode" "$mode.json"
done
python -m tools.x270_external_horizon_audit /path/to/maze current.json four.json all.json
python -m tools.x270_external_horizon /path/to/maze all repeat.json
cmp all.json repeat.json
```

Local protocol and code frozen before outcomes; same tree published afterward. No post-result thresholds changed.
