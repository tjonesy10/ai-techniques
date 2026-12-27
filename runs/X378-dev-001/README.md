# X378: Cached Strassen on one CPU thread

Frozen [protocol](../../docs/subcubic-cpu-protocol.md), [fixture](../../benchmarks/subcubic/x378-v1.json), and [preregistration](preregistration.json). All 48 synthetic cases completed; no model forwards. Standard one-level Strassen decomposes rectangular products, not the paper's fused Strassen-Winograd kernels. Native NumPy BLAS wins on this CPU. Amortized cached CPU ratio (median across both seeds/projections/regimes):

| Rows | Cached/BLAS |
|---:|---:|
| 2 | 1.523 |
| 16 | 1.426 |
| 64 | 1.558 |
| 128 | 1.307 |
| 512 | 1.267 |
| 1024 | 1.284 |

None of the 24 large cases met the registered 10% improvement threshold (indeed all were slower). Cached variant uses 1.75 times the original weight bytes in additional block factors, including contiguous copies, and the original weights remain present. Max cached relative error versus float64 was 8.22e-6; top1 agreement 6,984/6,984 in each regime. Independent replay verifies full relative errors and top1 counts, checks 1,872 scalar dot products and rejects a deliberately corrupted sample. Process peak RSS 136,612 KiB (all arms, including reference). Raw timing samples and preparation are in [report](report.json); [audit](audit.json) recomputes the criteria. Timing measurements are real, not independently timed by the verifier. One synthetic campaign family, no GPU fusion, no real model quality or wall-power claim. Adoption gate fails; use native BLAS on this hardware until a more efficient implementation demonstrates gains. Do not overgeneralize this negative result to fused GPU implementations.
