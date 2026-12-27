# X392: Demand-triggered postings for repeated recall

**Decision:** exact recall replicated, but do not adopt the end-to-end CPU policy yet. The preregistered first pass passed 6/6 gates; a post-hoc reverse-order timing diagnostic passed only 3/6. Retrieval-only savings are consistent across both executions; full-process causal savings are not.

Frozen commit 2f8d65b02cfec018a1cae00427b27978d6f20c10. [Protocol](../../docs/mrcr-repeated-query.md), [source](../../benchmarks/mrcr/x392-source.json). Fresh MRCR 8needle shard: 400 physical histories, 47 song targets excluded, 353 evaluated. All four arms match the original publisher answer and desired index on 353/353 official queries; 5,648/5,648 total lookups per arm including 5,295 controlled same-family counterfactuals. Each pass independently checked 22,592 receipts with zero wrong, false abstentions, or reference discrepancies; all three corruptions rejected. Reversed execution order produces identical receipts. Counterfactuals are not publisher benchmark scores.

| Arm | Primary CPU 1 / 16 (s) | Reverse CPU 1 / 16 (s) | Primary retrieval CPU at 16 | Reverse retrieval CPU at 16 | Logical index bytes |
|---|---:|---:|---:|---:|---:|
| scan | 5.353 / 6.934 | 2.190 / 3.750 | 1.710 | 1.666 | 0 |
| lazy | 3.148 / 3.188 | 2.001 / 2.032 | 0.326 | 0.218 | 21,848 |
| full | 2.795 / 2.857 | 2.534 / 2.565 | 0.364 | 0.275 | 4,751,685 |
| adaptive | 2.379 / 2.602 | 3.827 / 4.062 | 0.328 | 0.343 | 21,848 |

Primary adaptive full CPU is 62.5% lower than scan at 16, but reverse adaptive is 8.3% higher, and fails the one-query and lazy-relative gates too. Residual CPU (source decode, output-independent overhead and measurement overhead) varies substantially between arms: 2.274–5.224s in primary and 1.814–3.719s in reverse, likely order/environment effects; causal source decoding differences are not established. The preregistration gates and primary scores are unchanged. Reverse diagnostic is explicitly post-hoc, not independent heldout replication. At 16 retrieval-only adaptive saves 80.8% / 79.4% against scan, but lazy saves at least as much; adaptive remains cheaper than lazy on the first retrieval in both passes. Earliest measured retrieval-only crossover with scan is 8 queries for adaptive in both passes, and 8 primary / 4 reverse for lazy. Full-process observed crossover is 1 for all indexed arms in primary; in reverse lazy wins at 1, full at 8, adaptive never wins. This inconsistent ordering makes full-process policy selection unreliable.

Logical same-family postings require only 21,848 total serialized bytes vs 4,751,685 for full per-history postings (99.54% smaller), not actual RSS reduction. Source JSON 294,965,824 bytes; at 16 same-family requests 10,409,449 response bytes delivered (includes repeated responses). RSS ranges ~1,001,720–1,014,684 KiB in first pass, ~1,008,228–1,013,620 in reverse; no reliable memory savings. Full CPU per exact primary 0.001228s scan vs 0.000461s adaptive at 16; reverse 0.000664s vs 0.000719s. No model forward; exact text returned from source. Restricted grammar, stable history, homogeneous query family. No claim about natural-language understanding, diverse queries, or 20W. Source content is not redistributed.

Next: on unused 4needle shard, compare distinct requested identities, including repeat-heavy/novel-key mixes. Randomize arm order across small paired batches or run paired retrieval on the same decoded source with shared parse cost. Pre-register repeated timings and robust uncertainty before selecting a runtime.
