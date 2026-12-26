# X116: exact-gradient sliced vocabulary projection CPU microbenchmark

**Registered gates:** {'numerical': True, 'memory': True, 'latency': True}. At 1024 rows and 128-row slices, maximum loss delta 1.192093e-06, maximum relative input-gradient L2 2.200691e-07, peak RSS change -59.10%, median time ratio 0.690× dense. All three numerical, memory and latency gates must pass for this operating point.

[Preregistered protocol](../../docs/sliced-projection-experiment.md); [registration](preregistration.json). Same real pinned SmolLM2-135M tied head loaded float32; fixed synthetic activations, actual CE and backward w.r.t. hidden states. Each configuration is a fresh 4-thread CPU process, same 16-row warm-up, three repetitions. Dense uses one full logits matrix; sliced processes each token-row group and accumulates exact normalized CE gradients before proceeding. Frozen head; no upstream model gradient, GPU allocation claim, full system prefill, or power.

| Token rows | Slice | Max abs loss delta | Max rel grad delta | Peak KiB | Median s | RSS reduction | Time ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 384 | dense | 0 | 0 | 676,736 | 0.1988 | 0.00% | 1.000 |
| 384 | 32 | 2.38e-07 | 0 | 459,624 | 0.2212 | 32.08% | 1.113 |
| 384 | 128 | 4.77e-07 | 0 | 469,312 | 0.1705 | 30.65% | 0.858 |
| 1024 | dense | 0 | 0 | 1,172,612 | 0.5082 | 0.00% | 1.000 |
| 1024 | 32 | 6.56e-07 | 2.2e-07 | 466,724 | 0.4315 | 60.20% | 0.849 |
| 1024 | 128 | 1.19e-06 | 2.2e-07 | 479,596 | 0.3507 | 59.10% | 0.690 |

At 1024 rows, one FP32 logits matrix is 201,326,592 B versus 25,165,824 B for one 128-row slice, an arithmetic 8× reduction of that tensor alone. RSS includes model head, interpreter, torch allocator, initialization and hash buffers; not an 8× system memory reduction. Whole candidate shell 17.943s, peak max across isolated configuration processes 1,172,612 KiB. No physical watts.

## Verification

Independent audit checked 12,672 hidden-gradient rows and 72 FP64 analytic row gradients/losses against the actual pinned head, five deliberate corrupted receipts rejected; 3.073s. Repeat both dense and sliced 1024 once (three timings each): {'1024-0': {'gradient_maxabs': 0.0, 'loss_maxabs': 0.0, 'exact_gradient': True, 'exact_row_loss': True}, '1024-128': {'gradient_maxabs': 0.0, 'loss_maxabs': 0.0, 'exact_gradient': True, 'exact_row_loss': True}}, 8.642s shell. These numeric controls establish the isolated CPU objective only, not other kernels or full model training. [Aggregate receipts](summary.json).

Reproduce with [pinned X106 checkpoint](../X106-dev-001/assets.json), Python 3.12, torch 2.8.0+cpu and NumPy:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/sliced_projection.py MODEL135 LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/sliced_projection_audit.py MODEL135 LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/sliced_projection.py MODEL135 REPEAT_OUT --repeat
```
