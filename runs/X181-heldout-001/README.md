# X181: sparse gradient and exact lazy neural table optimizer (aborted full gate)

Frozen protocol: [X181](../../docs/sparse-neural-table-optimizer-protocol.md) and [preregistration](preregistration.json). The WikiText arm completed 9 independent CPU fits (two matched seeds and one repeat per policy), each with 131,072 next-token training predictions. The first Shakespeare run stopped before writing a scored receipt: the test split contains 389 complete non-overlapping windows, 384 were reserved by the three previous 128-window selections, leaving only five; the prespecified fourth 128-window selection is impossible. The full experiment is aborted, not a successful two-corpus trial. No post-result window selection or altered gate.

| WikiText paired seed | Dense NLL | Lazy NLL | Dense allocated table state | Lazy allocated table state | Lazy/dense fit time |
|---|---:|---:|---:|---:|---:|
| 313 | 5.268397 | 5.268396 | 2,228,232 B | 2,490,376 B | 1.078 |
| 317 | 5.217247 | 5.217247 | 2,228,232 B | 2,490,376 B | 1.346 |

The sparse-gradient-densified control agrees to <1e-7 NLL. Sparse coalesced gradient payload is about 1.63% of dense; however the lazy state is **11.8% larger** and whole optimizer state **7.3% larger**, with mean fit 20.2% slower. Peak RSS is essentially unchanged. The original 25% state reduction gate fails on both completed pairs, regardless of the missing corpus. 22,011–22,059 of 32,768 rows were actually used; geometric growth rounds capacity to all 32,768. Even perfectly compact active row state with a full row-to-slot map would require roughly 1.72 MB, above the 1.67 MB gate. This is a concrete distinction between sparse gradient payload, allocated optimizer state, and whole-fit efficiency.

[audit.json](audit.json) was produced by an after-the-failure partial audit using the frozen validation function, independently recounting hashed indices and checking the nine receipts, loss sums, probe, causal gate, matching starts and state accounting; three exact repeats and six corrupted controls. Time is measured in standalone CPU processes, not isolated hardware; no power measured. No raw corpus or weights shipped.

Reproduce the WikiText portion with the pinned source arrays and manifest, using `python -m tools.x181_run wiki SOURCE runs/X160-heldout-001/tokenizer-a.json RECEIPT ARM SEED` for dense, sparse_dense, lazy and seeds 313/317; repeat seed313 as ARM-repeat.json. Run `python -m tools.x181_partial_audit SOURCE RECEIPT_ROOT AUDIT_JSON`. The originally frozen full auditor is unchanged.

Next: register a new, larger but matched table with explicit active-row allocation granularity and preflight all evaluation windows before training. Reuse limited Shakespeare heldout set honestly; additional evidence on a fresh WikiText slice. Do not reinterpret X181 as a success.
