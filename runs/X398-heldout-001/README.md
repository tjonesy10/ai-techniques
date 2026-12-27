# X398: Preference memory under a bounded evidence packet

**4/5 gates; no adoption.** [Protocol](../../docs/prefeval-retrieval-protocol.md), [source manifest](../../benchmarks/prefeval/x398-source.json), commit b57a12eba61c05ea19017eca2043275b77fa9c93. PrefEval author repository revision 50795054b5ff5f418d2b768a331d71e480f93331; all 61 input file hashes verified before scoring. All 3,000 queries retained. Each has one source preference episode and 300 real source distractor pairs. The retrieval test is not the authors' preference-following answer evaluation. Source text is not redistributed (CC BY-NC 4.0). No model API or power measurement.

| Arm | Complete packet /3000 | Explicit /1000 | Choice /1000 | Persona /1000 | Arm CPU seconds | Serialized bytes |
|---|---:|---:|---:|---:|---:|---:|
| All turns BM25 | 1446 (48.20%) | 268 | 717 | 461 | 1.950 | 23,709,907 |
| User turns BM25 | 1639 (54.63%) | 324 | 771 | 544 | 1.166 | 23,042,622 |
| Rank fusion | 1810 (60.33%) | 352 | 797 | 661 | 3.654 | 23,522,593 |
| Fusion + fixed preference cue | 1914 (63.80%) | 369 | 780 | 765 | 4.024 | 23,603,580 |

Cue gain +3.47pp over fusion passes; form-wise change +1.7pp explicit, -1.7pp choice, +10.4pp persona passes. The 3.45x CPU ratio relative to the cheapest user-only arm fails the 2.5x cap. CPU seconds per complete source episode .00210 cue vs .00071 user-only, excluding common setup/audit. All 15 too-large persona episodes remain failures. Mean gold rank before packing 62.82/35.92/45.78/30.92 respectively; ranking and packing aren't equivalent. Exact user-only BM25 is a useful cheap baseline; even the best arm misses 631 explicit source episodes. A preference signal helps for longer persona conversations but does not reliably identify short explicit statements when query words differ.

Per-arm fusion CPU includes both component ranking costs; shared index setup .102s, scorer combined 5.355 CPU/5.358 wall seconds before writing JSON, 34,980 KiB process RSS. Audit 1.093 CPU seconds, all 12,000 exact evidence packets checked, all three corrupted receipt controls rejected. A post-primary rerun with PYTHONHASHSEED=0 is an extra reproducibility check, not another independent test: same receipt digest and counts, same failed CPU gate (4.434 vs 1.232 seconds). No attempt to tune thresholds after seeing results.

Scope: episode-level retrieval using benchmark-specific episode boundaries and identical distractor corpus; the three forms are related questions, not independent trials. Exact gold packet inclusion is not preference inference, truth, permission or answer accuracy. Independent audit verifies identities, content, budget and hits, not the ranking implementation itself. New cohort is now development. Next use one index plus a bounded preference prior (avoid paying for two scorers), and verify on a distinct source rather than tune on this entire cohort; then separately test answer correctness on author MCQ labels under the same payload budget.

Reproduce in a checkout of this repository; clone the pinned PrefEval data separately, verify the manifest:
```sh
timeout 180 python tools/x398_prefeval.py /tmp/prefeval/benchmark_dataset /tmp/x398.json
timeout 180 python tools/x398_prefeval_audit.py /tmp/prefeval/benchmark_dataset /tmp/x398.json /tmp/x398-audit.json
```
