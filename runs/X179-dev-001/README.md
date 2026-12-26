# X179: measured direct virtual-block lookup placement

**Grouping gate fails (0/8).** Real aligned O_DIRECT sequential reads on the cloud scratch ext4 virtual block filesystem show the cost of splitting shallow and deep slices across pages: at matched global 64-page cache, grouped requires roughly twice as many physical reads than fully packed. Deadline-aware caching/order can reduce computed exposed stall despite this traffic; partition gate passes only 15/24, including noise-only comparisons of identical packed cache policy. No physical NVMe/GPU or power claim.

[Protocol](../../docs/direct-block-ngram-tiering-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Register 81231768bad1116481d78f937ae349beb8eb6598, freeze 3026043bce036455406b2b3e74c4cce3ee098bbe. Same 1,572,864 logical bytes in all three layouts. Separate/grouped on-disk 1,572,864 bytes, packed 1,601,536 due to page packing (28,672 padding). Files fsync'd; 4096-byte aligned mmap preadv O_DIRECT returned exactly 4096 on every direct read. This bypasses OS page cache on this virtual filesystem, not necessarily hypervisor/device caching. No SSD hardware identification. Real token sequences from X143, same source as X146; new stable and synthetic revisit windows, not independent external text. Synthetic deterministic row contents, no actual model inference. Each policy has 256KiB page payload except no cache. Measured I/O arrivals feed nominal 0.3/3/9.3ms site deadlines to **compute** stalls; no actual GPU/compute timing or parallel I/O.

| Batch 6, stable/revisit | Direct reads (stable/revisit) | Computed mean exposure ms first | Computed mean exposure ms repeat |
|---|---:|---:|---:|
| Full packed global EDF | 1,246 / 1,240 | .595 / .531 | .575 / .573 |
| Grouped global EDF | 2,450 / 2,427 | .552 / .421 | .668 / .726 |
| Separate global EDF | 3,671 / 3,685 | .551 / .593 | .641 / .692 |
| Grouped partition EDF | 2,333 / 2,315 | .447 / .409 | .475 / .436 |
| Separate partition EDF | 3,691 / 3,692 | .341 / .330 | .438 / .425 |
| Separate global shuffled | 3,674 / 3,679 | 2.107 / 1.911 | 2.129 / 2.123 |

Separate partition vs global improves batch-6 exposure consistently in both phases/repeats (all four gates), with slightly more reads. Grouped partition improves batch-6 stable both repeats and revisit in repeat, fails first revisit. Full packed partition and global are the same cache algorithm/capacity: observed timing gate differences on four batch-1 comparisons are **control noise**, not a mechanism gain. Batch-1 mean exposure is often near zero and p95 zero; avoid ratio conclusions. Separate/global actual full-step elapsed batch-6 stable/revisit 2.368/2.548ms first, 2.588/2.744ms repeat; full packed .897/.833 and .877/.877ms. For this blocking CPU read workload, packed transfers fewer bytes and completes read preparation faster even where some grouping early-site deadlines look better. Genuine shuffled-order control now separates early-site availability from EDF unlike X146. Direct-read wall times fluctuate by replay; no definitive claim about physical storage.

Each repeat 24 scenarios ×384 steps = 9,216, 108,892 direct reads ×4096 bytes =446,021,632 bytes including warmup; two repeats 18,432 independently replayed step receipts with identical data/cache/request semantics, six corrupted receipts rejected, file SHA hashes exact. Mean and p95 read/step duration per phase in audit. Setup .143/.097s, whole process 10.784/11.257s, RSS 13,592/13,608 KiB; timing includes host work, file creation and verification, not separate power/energy. No per-step trace or source tokens published. The next decision is real overlap with compute, concurrent page requests, heterogeneous deadlines and larger blocks/caches; do not infer universal tiering from sequential virtual block I/O.

```sh
python -m tools.x179_run /path/to/X143/cases.json /ext4/scratch/files /ext4/scratch/first
python -m tools.x179_run /path/to/X143/cases.json /ext4/scratch/files /ext4/scratch/repeat --reverse
python -m tools.x179_audit /path/to/X143/cases.json /ext4/scratch/first /ext4/scratch/repeat /tmp/x179-audit.json
```
[Aggregate timing, all configurations and gates](audit.json).
