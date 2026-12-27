# X393: Paired diverse-query memory indexing

**Decision:** do not adopt the tested fourth-distinct-key promotion rule under the preregistered universal efficiency gate. It passed 9/11 gates; both best-fixed-arm cost gates failed. Use scan for isolated lookup, lazy postings for repeat-heavy retrieval, and full postings when diverse demand is known. This is a mechanism-level recommendation, not an autonomous policy selected on heldout data.

Frozen commit 1ac952e2052585a6bcf662dcc14f0f9b2db31bd6. [Protocol](../../docs/mrcr-diverse-query.md), [source](../../benchmarks/mrcr/x393-source.json). Fresh first 4needle MRCR shard: 400 histories, 43 official song targets excluded, 357 evaluated. At each of three mixes (1, 4, 16 distinct real request identities), each arm recovered 357/357 official targets, 5,712/5,712 positive lookups and 714/714 negative queries (impossible ordinal or absent identity). Two timing passes, four arms, three traces: 137,088 nonnull receipts independently verified, 17,136 correct abstentions, no wrong proposal, reference discrepancy, or false null. All three deliberate corruptions rejected. Every receipt matches across arms and timing passes. Counterfactuals are controlled source-generated requests, not additional official benchmark scores.

| Distinct real keys | Arm | 16-query retrieval CPU, passes 1 / 2 (s) | Shared-common estimate, passes 1 / 2 (s) | Logical index bytes at 16 |
|---:|---|---:|---:|---:|
| 1 | scan | 1.578 / 1.527 | 2.428 / 2.378 | 0 |
| 1 | lazy | 0.217 / 0.238 | 1.067 / 1.089 | 16,780 |
| 1 | full | 0.284 / 0.300 | 1.134 / 1.150 | 4,589,748 |
| 1 | adaptive | 0.311 / 0.302 | 1.162 / 1.152 | 16,780 |
| 4 | scan | 1.280 / 1.261 | 2.131 / 2.111 | 0 |
| 4 | lazy | 0.763 / 0.748 | 1.613 / 1.599 | 54,119 |
| 4 | full | 0.302 / 0.280 | 1.153 / 1.131 | 4,589,748 |
| 4 | adaptive | 0.538 / 0.558 | 1.389 / 1.408 | 4,589,748 |
| 16 | scan | 1.436 / 1.580 | 2.287 / 2.430 | 0 |
| 16 | lazy | 2.932 / 2.917 | 3.783 / 3.768 | 205,270 |
| 16 | full | 0.293 / 0.349 | 1.144 / 1.199 | 4,589,748 |
| 16 | adaptive | 0.565 / 0.570 | 1.416 / 1.421 | 4,589,748 |

Adaptive saves 80.3%/80.2% retrieval CPU over scan in same-key mix and 57.9%/55.7% in four-key mix, but misses the <=1.20× fastest fixed absolute common-inclusive gate in both timing passes (four keys 1.205×/1.246×; 16 keys 1.238×/1.185×). Same-key demand index is 16,780 vs full 4,589,748 logical bytes (99.63% smaller); full index is much cheaper than lazy repeated scans for many distinct keys, but only logical serialized index sizes measured. Lazy at 16 distinct keys takes 2.93/2.92s retrieval vs scan 1.44/1.58s. Adaptive first query is within 1.10× scan in all mixes both passes. At 16 queries, same-key lazy is cheapest, full cheapest at four and 16 keys. Full 16-query common-inclusive cost approximately halves vs scan in diverse cases. Paired 8-row block ratios preserved in audit.

Shared input parse and query-construction CPU 2.552s divided among three traces (0.851s offered to each hypothetical arm/trace/pass); this is not isolated full-process CPU and allocating all common overhead to any one trace would change ratios. Combined actual process CPU 29.364s (before report serialization), 1,038,560 KiB peak RSS, 307,338,772 raw source prompt bytes. Timing is more tightly matched than X392 because each arm accesses the same decoded history in rotated order; no causal per-arm RAM or wall-power claim. Timing passes reuse the same cases. Source text not published: only per-history canonical trace digests plus aggregate counts. Independent auditor can reproduce hash and coordinate checks from original source. Source-generated identities make this a favorable exact query grammar, not ordinary free text.

Next: test a query-intent parser against paraphrase and ambiguity on an unused second MRCR shard, or switch to a fresh real multi-session memory dataset. A later index policy should compile an exact identity and preserve source scope before attempting semantic mapping. For promotion thresholds, calibrate on development histories and hold out distinct workload skew, including long idle gaps, updates and deletion; do not retune this heldout set and claim independent validation.
