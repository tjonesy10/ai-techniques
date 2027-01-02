# X685 — deterministic EntailmentBank cohort freeze

**Metadata freeze passes.** The 31 previously eligible singleton IDs were independently reproduced by direct row-frequency counting, with precisely the X684 eligible-component digest. Fixed SHA256 order partitions them into 12 qualification and 19 reserve components; reversed enumeration and independent set-based manifest checks agree. The [manifest](summary.json) publishes hashes only; the [protocol](../../docs/entailmentbank-cohort-freeze.md) and [implementation](../../tools/x685_entailment_freeze.py) reconstruct it from the exact pinned sources. No source text or gold outputs are published.

Two byte-identical replays used 4.102306 CPU seconds, 2.475328 elapsed seconds, peak child RSS 157,448 KiB. All 25 focused/prior tests passed, including six invalid membership/overlap controls and a reversed-order check. This freeze does not establish semantic or pretraining disjointness.

Next define the task and independent acceptance (proof structure, semantic support, and target closure) before selecting qualification outputs. Task-1 leaves are answer-conditioned. No proof, hypothesis, label or intermediate output selected, zero model forwards, no scores. Reserve stays closed to tuning.
