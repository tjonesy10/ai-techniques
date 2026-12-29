# X494: compact output-head compilation with a checked error boundary

[Protocol](../../docs/wsp-compiled-head-protocol.md); original and corrected freeze hashes retained. The initial execution stopped on a checksum-restoration test mistake, transparently corrected before the full replay. See [correction](launcher-correction.md). The source is the same actual X493 pretrained Dory hidden-state diagnostic, not a new generalization test. Fit uses the original train data and validation-selected lambda at each depth. No new semantic labels or raw embedding vectors added to the repository, no backbone edits or extra forward passes.

| Loop depth | Head bits | Guarded primary release | Unguarded sign mismatch vs reference | Guarded wrong vs original labels | Near-boundary releases | Near-boundary unguarded mismatch | Complete bytes | FP32 compression | Real error bound | Guarded head CPU s (176 incl. exact rational norm) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 8 | 31/48 | 0 | 1 | 0/16 | 6 | 3163 | 3.89x | 0.54019 | 2.443 |
| 1 | 4 | 0/48 | 0 | 0 | 0/16 | 7 | 1627 | 7.56x | 8.0666 | 2.405 |
| 2 | 8 | 16/48 | 0 | 0 | 0/16 | 6 | 3163 | 3.89x | 1.0806 | 2.413 |
| 2 | 4 | 0/48 | 11 | 0 | 0/16 | 8 | 1627 | 7.56x | 16.04 | 2.568 |

Both learned reference heads matched X493 scores to 1e-9 and reference prediction signs exactly. Reference actual semantic accuracy is 41/48 at either loop; a mathematically sound sign relative to the learned reference is **not proof of a correct answer**. Guarded head releases agree with exact rational evaluation over stored float64 reference weights and normalized features. Integer norm bounds and dot-product error independently checked on every row and constructed near-zero margin control, no wrong reference release. The artifact SHA must be trusted independently of its embedded checksum; a recomputed digest on changed body cannot authorize it. All original mutated artifacts rejected, restored exact original bytes accepted for checksum-only restoration. Stale revision, invalid shape, nonfinite and out-of-ball inputs rejected. Recompiled bytes and predictions identical. This is not a formal proof of the backbone, distribution shift, or a safe real-world decision.

4/6 gates. 704 exact rational score/guard observations; zero reference-wrong releases; 32 mutated artifacts rejected. Depth 1: int8 31/48 guarded, int4 0/48; Depth 2: int8 16/48 guarded, int4 0/48; no head-level adoption. Total replay CPU 44.951 s including exact rational checks, repeated compilation and verification. The guard implementation uses Python rational domain verification, not optimized native inference. Head-only compression omits model, KV and embedding storage; no end-to-end speedup or power claim. Reference learned weights (NPZ) and compiled integer head files are separate derived research outputs; no raw embeddings committed. Reproduce after replaying [X493](../X493-heldout-001/README.md):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x494_head.py /tmp/x493-replay /tmp/x494-replay
```

The trusted expected SHA for each artifact appears in summary.json; it must be carried from the trusted release, not recalculated from an untrusted input. Mathematical bound applies only to the declared unit-ball domain. Next: test whether a text-specialist registry can use these compact guarded heads where it needs model features anyway; avoid calling a 4B model solely to replace simpler ordered rules.
