# X182: bounded sparse optimizer allocation in real tiny text-model training

[Registered protocol](../../docs/sparse-neural-table-allocation-protocol.md). This is a new experiment motivated by the negative, partial X181; not a repair of its result. Matched 65,536×16 shared hash table, same 1,152 reserved rows, same three-block small text model, same learned parameters and optimizer semantics across arms. Sparse state stored by activated row, exact elapsed zero-gradient replay before access and at checkpoint; geometric vs capacity rounded to 1,024 rows. Each fit has 131,072 next-token predictions. WikiText fifth fresh disjoint slice; Shakespeare all complete heldout windows (reused data, not new independent evaluation). Two seeds and repeat per arm/corpus, 18 fits.

| Corpus | Dense test NLL | Block test NLL | Table optimizer bytes (dense → block mean) | Whole optimizer bytes (dense → block mean) | Mean fit (dense → block) | Peak RSS (dense → block mean) |
|---|---:|---:|---:|---:|---:|---:|
| WikiText | 5.268507712 | 5.268507626 | 4,456,456 → 1,847,304 | 5,806,548 → 3,197,396 | 4.401→4.486 s | 357,014→345,706 KiB |
| Shakespeare | 4.661129434 | 4.661129274 | 4,456,456 → 1,662,984 | 5,806,548 → 3,013,076 | 4.755→4.388 s | 345,686→336,658 KiB |

All four paired quality and state gates pass, both corpus mean fit gates pass. Largest heldout NLL difference from dense <2.5e-7 nats. Block allocation reduces table optimizer state by 57.7–62.7%, whole optimizer tensor/array payload by 44.3–48.1%; process RSS only roughly 2.6–3.2% lower. Geometric already saves 41.2% table state relative to dense; finer allocation saves 28.1–36.6% more relative to geometric. Coalesced per-step gradient payload ~0.8% of dense. Block growth causes 19–22 allocations and 12.5–16.9 MB copied over each fit; geometric is faster on Shakespeare, so finer growth is not uniformly faster. Block mean WikiText fit is 1.9% slower than dense and Shakespeare 7.7% faster; this is small-model local timing rather than a general speedup claim. No energy measured.

The advantage requires genuinely sparse activation. Here 19,170–21,537 distinct rows used of 65,536; X181's 22k/32k density could not reach its registered state gate even with perfect allocation. Table parameters themselves are not compressed, and other optimizer tensors, activations and process overhead remain.

[Independent audit](audit.json) checks 18 receipts, row access census and growth/copy byte counts, NLL sums, causal and numerical probes, matched starts and initialization, exact six repeats and twelve deliberately corrupted receipts rejected. No raw tokens or weights shipped. Reproduce using pinned manifests and arrays per corpus, `python -m tools.x182_run CORPUS SOURCE MANIFEST RECEIPT ARM SEED`, arms dense/geom/block, seeds331/337 and repeat331; run `python -m tools.x182_audit WIKI_SOURCE SHAKESPEARE_SOURCE RECEIPT_ROOT AUDIT_JSON`.

Not a reproduction of Ember, Chorus or an LLM benchmark. The result supports measuring access density and physical allocation rather than extrapolating optimizer-state savings to general intelligence or whole-system power.
