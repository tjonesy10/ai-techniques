# X155 — independently trained shared hashed memory tables

**Mixed result:** shared-small fails registered quality noninferiority, but shared-equal passes the exploratory same-parameter quality gate. This is evidence for testing sharing further, not confirmation of Chorus's reported 87% table savings.

[Registered protocol](../../docs/ngram-table-sharing-protocol.md) • [audit](audit.json) • [source comparison](../../docs/shared-table-deadline-placement.md)

Actual CPU training of four 3-block byte-level causal transformer variants on pinned WikiText-2 raw-v1 publisher training split, 384 steps ×8 sequences ×64 predicted bytes, 196,608 training tokens per arm per seed. Three paired seeds with same train windows and backbone initial hashes; 8,192 heldout test bytes and 4,096 validation bytes per fitted model. Four seed-17 exact independently fit repeats; 16 fitted models, 3,145,728 total training tokens. All source Parquet and card SHA256 checked. Separate per-site tables vs one shared row vector with site-specific gates, isolated from NVMe/serving claims. Equal-capacity shared uses more hash rows per lookup, so it jointly changes collisions and sharing; not a pure representation sharing effect.

| Arm | Test NLL ↓ | Validation NLL ↓ | Table bytes | All parameter bytes | Optimizer tensor bytes | Fit seconds mean | Peak process KiB mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain | 2.48463 | 2.48136 | 0 | 339,520 | 679,208 | 2.777 | 460,768 |
| Separate | 2.23438 | 2.21876 | 98,304 | 475,264 | 950,744 | 4.381 | 464,497 |
| Shared-small | 2.26254 | 2.24356 | 32,768 | 409,728 | 819,664 | 3.134 | 472,037 |
| Shared-equal | **2.21942** | **2.20399** | 98,304 | 475,264 | 950,736 | 3.257 | 467,837 |

Shared-small table -66.7%, all parameters -13.8%, mean fit -28.5% vs separate, but quality worsened by +.02816 nats (paired +.03257, +.02345, +.02846, all beyond .02 margin), measured peak process memory slightly **higher**. Still improves NLL vs plain by .22209. Shared-equal improves NLL .01497 nats at same table and total parameter bytes, better in every seed; mean fit 25.7% lower but RSS slightly higher. Preliminary 3-seed comparison, no broad inference. Shared-small passes byte/time/plain-gain/repeat checks but fails both quality checks, so overall fails. Shared-equal exploratory gate passes. Timings are observed CPU process runs in shared environment, with some concurrent light lab validation activity; not isolated throughput/energy results.

Independent audit reconstructs source byte counts, train-window hashes, matched backbone hashes, heldout indexes, parameter and optimizer accounting, per-window loss sums, causal future-byte perturbation; all 16 receipts accepted, six corruptions rejected. Seed-17 repeat identical final model hashes and NLL. Fit time excludes source load, startup and scoring; heldout scoring means .045–.055s. RSS includes source byte arrays and framework/optimizer overhead, not isolated inference memory. No trained model weights, raw text, energy or USD published. Training warnings about converting scalar loss to Python float do not affect stored predictions; exact repeat verified.

**Next:** test 768/1024 shared rows along the quality/size frontier with a new preregistration and fresh heldout windows; distinguish hash collisions from representation sharing with common row assignment and same budget. Following proof-of-concept, test token-level text tasks, reasoning and actual inference memory under separate versus shared loads and measured I/O. Do not claim a production deployment or general reasoning improvement.

Reproduce (pinned WikiText-2 raw Parquet files plus card as described by source registry; Python 3.12/Torch 2.8.0 CPU/PyArrow 25.0.1):
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m tools.x155_run SOURCE OUT/plain-17.json plain 17
# repeat for separate, shared_small, shared_equal and seeds 17,23,41.
# repeat seed 17 each as OUT/<arm>-repeat.json
python -m tools.x155_audit SOURCE OUT
```
