# Learned lookup vs external evidence memory

Maintainer lead: compare Engram, unigram PLE, N-gram PLE, and external retrieval. Primary [N-gram PLE v1](https://arxiv.org/html/2612.13575v1), David Tarjan, 8 December 2026; [Gemma 3n official architecture overview](https://gemma.ai/models/gemma-3n/); [Engram v2](https://arxiv.org/abs/2601.07372v2). Related to [conditional memory and KV compression](conditional-memory-and-kv-compression.md) and [hierarchical memory](hierarchical-memory.md).

| Mechanism | Address and injection | Editability | Cost boundary |
| --- | --- | --- | --- |
| Engram | Hashed token suffixes, selected layers, context scalar gate | Learned; no guaranteed local factual edit | Tables, host capacity and lookup/transfer |
| Unigram PLE | Token-specific slice and gated injection across participating layers | Learned | Tables, layer projections, cache/streaming |
| N-gram PLE | Exact unigram + hashed bigram/trigram, packed slices, channel-wise gate | Learned | More readout sites; host/SSD and staging buffers |
| External retrieval | Query against explicit records or passages; retrieve evidence into context or tool results | Direct, versioned, inspectable updates possible | Source storage, index, query/rerank, prefill and KV, verification |

**Source verification.** N-gram PLE Tables 2–4 report 1B dense baseline 32.50%, Engram 33.21%, unigram PLE 36.88%, N-gram PLE 37.90% on the same eleven-task mean; the three lookup variants total 2B parameters (active range 1.01–1.04B), dense baseline 1.01B total. At 733M, unigram PLE 31.27 and N-gram PLE 30.98 are statistically indistinguishable; not a universal win over all alternatives. On a 7B MoE, equal-compute N-gram PLE gains 0.55 percentage points over all experts with 95% interval [-0.2,1.3]. This is training evidence, not a claim of an available checkpoint delivering those scores.

**Critical serving qualification.** Section 6 and Appendix E explicitly use dummy W4A16 backbone weights and replayed WikiText token windows for the 27B benchmark; the larger dummy-weight MoE also has random routing. A 108B FP8 table (122.9 GiB packed), behind 26 GB DRAM cache and enterprise NVMe RAID0, incurred 3% prefill throughput loss and 1.25–1.32 ms extra per step vs no PLE. These are useful system-cost measurements but not trained-model inference quality. On the 8-GPU 120B prototype, SSD prefill throughput fell 24% and decode overhead depended on batch. On a consumer PC the logical table was folded onto a smaller physical file, not the full table. Thus the latency ranking across Engram, PLE and RAG is not established by those separate tests. Gemma 3n's 1.91B effective parameters for E2B involve skipping modalities and caching PLE, not a guarantee of 2 GB end-to-end RAM.

## Combined architecture hypothesis

Keep local syntactic/static learned knowledge in the backbone or learned lookup tables, use a small exact externally maintained world model plus retrieval for fresh and private claims, and compress transient KV only after capability checks. No parametric table is authoritative for current facts. Preserve provenance, revision, source permissions and exact identity; retrieval may miss or provide misleading evidence, even with source citations. Direct key/SQL retrieval can be cheaper than prompt RAG for known identifiers.

1. Trace replay: same corpus, token addresses and table bytes; compare one-site vs all-site contiguous packed reads, simulated logical cache and measured mapped-file working set separately. Compare direct exact external lookup vs a retrieved-passage context budget. Include repeated, cold/random, collision and revision workloads, avoiding neural quality claims from trace simulation.
2. A tiny trainable controlled reference: fixed synthetic token composition and verified labels, equal total learned capacity, compare no lookup, singleton, sparse multi-token, and per-layer gating; separately evaluate unseen combinations and edited facts. For genuine language tasks test independent public sequences. Measure training, inference and verification rather than just active parameter count.
3. Factorial experiment on compatible checkpoints only: backbone lookup on/off, external evidence on/off, compressed KV on/off. Allow abstention and explicit unknown, test fixed pretraining facts separately from later revisions, account for retrieval misses, storage, context tokens and peak working set. No high-cost training, new hardware or remote inference approved.


See also [shared-table and deadline placement](shared-table-deadline-placement.md) for Chorus and SlackTier, including earliest-reader deadlines.
