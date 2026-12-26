# X183: observed dependency waits with concurrent direct reads

[Protocol](../../docs/concurrent-deadline-placement-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Real 4-worker O_DIRECT reads at the virtual ext4 block filesystem, with actual CPU SHA256 consumer work between three reads and measured live dependency wait. This is not GPU inference, real NVMe hardware identification, or neural quality. All layouts preserve the same synthetic per-site rows and use 64 pages (256 KiB) cache payload. Per-step staging holds checked rows separately; cache admissions in deterministic issue order. The displayed wait includes minimal future retrieval overhead, not pure kernel stall. Wall includes submission, work, waits, row verification and cache admission.

**Registered separate-layout batch-six gate passes in both scenario orders.** But deadline ordering accounts for nearly all improvement, not distinct partitioning.

| Policy (separate, batch 6) | Median wait first/repeat (ms) | p90 full step first/repeat (ms) | Direct reads each |
|---|---:|---:|---:|
| Global LRU shuffled issue | 2.586 / 2.980 | 14.600 / 13.185 | 2,746 |
| Global LRU EDF issue | 0.970 / 0.951 | 12.454 / 11.434 | 2,742 |
| Partitioned EDF | 0.984 / 0.918 | 12.507 / 12.128 | 2,780 |
| Fully packed global LRU shuffled (layout control) | 0.866 / 0.787 | 11.524 / 10.830 | 956 |

Partitioned EDF vs shuffled separate: wait fell 61.9% and 69.2%; p90 full step fell 14.3% and 8.0%, reads increased 1.24%. Against global EDF, partition has mixed waits and slightly higher p90 step in both repetitions. Fully packed shuffled beats both separate EDF arms on median wait, p90 full step and total reads for batch6. Grouped/partition reduces wait against grouped/shuffle but increases p90 full step in both repeats. **Do not claim that partition or grouped sharing universally wins, or that reported 36% production throughput would reproduce here.** Earliest required site controls the read deadline for a packed record; full packed saves I/O even where it sacrifices scheduling flexibility. Results depend on workload, cache capacity, actual storage and consumer compute.

Reused trace steps 192–287, 18 configurations ×96 steps ×2 repeats =3,456 independently audited step receipts, 39,044 actual aligned 4KiB reads =159,924,224 bytes. Exact semantic repeat (requests, contents, cache outcomes, hashes), six deliberately corrupted receipts rejected. Runtime 18.71/17.93 s, peak RSS 27,356/27,352 KiB. Setup makes verified file hashes; bytes transferred at virtual block layer do not imply physical SSD traffic. No raw trace, no power. [Aggregate configuration and audit receipts](audit.json).

Reproduce from pinned X143 trace (hash in manifest):
```sh
python -m tools.x183_run CASES_JSON EXT4_FILES FIRST
python -m tools.x183_run CASES_JSON EXT4_FILES SECOND --reverse
python -m tools.x183_audit CASES_JSON FIRST SECOND AUDIT_JSON
```
Next: vary cache budget and actual compute workload with locked acceptance gates, and couple learned representations to independently measured policy. The architecture and serving improvements are not multiplicative by default.
