# X117: old-value authority, repeated revisions and memory interference

**Registered outcome:** Stable recall 253/256 exact-old-value difference vs 1/256 best coupled; max relative restoration 2.57e-15. Gate True; at noise .75, archive 1024/1024 vs hybrid 890/1024, no wrong accepts.

[Preregistered protocol](../../docs/revision-capacity-experiment.md); [registration](preregistration.json). Eight seeded synthetic Gaussian vector catalogs, four working-set loads, 16 revisions and exact rollbacks of 75% of facts, 11 read snapshots and three fixed query noise levels. No natural-language interpretation or model inference. Known entity vectors and value prototypes are supplied, not learned.

| Load | Arm | Stable at insertion | Stable after 16 rollbacks | All correct after rollback | Noise .75 correct / wrong / abstain |
|---:|---|---:|---:|---:|---:|
| 32 | exact-id | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 32 | nearest | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 32 | nearest-gated | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 32 | coupled1 | 64/64 | 63/64 | 255/256 | 247 / 9 / 0 |
| 32 | coupled25 | 64/64 | 18/64 | 210/256 | 202 / 54 / 0 |
| 32 | difference | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 32 | inferred | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 32 | hybrid | 64/64 | 64/64 | 256/256 | 256 / 0 / 0 |
| 64 | exact-id | 128/128 | 128/128 | 512/512 | 512 / 0 / 0 |
| 64 | nearest | 128/128 | 128/128 | 512/512 | 512 / 0 / 0 |
| 64 | nearest-gated | 128/128 | 128/128 | 512/512 | 512 / 0 / 0 |
| 64 | coupled1 | 81/128 | 10/128 | 394/512 | 376 / 136 / 0 |
| 64 | coupled25 | 127/128 | 3/128 | 387/512 | 381 / 131 / 0 |
| 64 | difference | 128/128 | 128/128 | 512/512 | 508 / 4 / 0 |
| 64 | inferred | 128/128 | 128/128 | 511/512 | 505 / 7 / 0 |
| 64 | hybrid | 128/128 | 128/128 | 512/512 | 508 / 0 / 4 |
| 128 | exact-id | 256/256 | 256/256 | 1024/1024 | 1024 / 0 / 0 |
| 128 | nearest | 256/256 | 256/256 | 1024/1024 | 1024 / 0 / 0 |
| 128 | nearest-gated | 256/256 | 256/256 | 1024/1024 | 1024 / 0 / 0 |
| 128 | coupled1 | 17/256 | 0/256 | 601/1024 | 443 / 581 / 0 |
| 128 | coupled25 | 216/256 | 1/256 | 769/1024 | 693 / 331 / 0 |
| 128 | difference | 253/256 | 253/256 | 1003/1024 | 890 / 134 / 0 |
| 128 | inferred | 253/256 | 7/256 | 701/1024 | 498 / 526 / 0 |
| 128 | hybrid | 253/256 | 253/256 | 1003/1024 | 890 / 0 / 134 |
| 256 | exact-id | 512/512 | 512/512 | 2048/2048 | 2048 / 0 / 0 |
| 256 | nearest | 512/512 | 512/512 | 2048/2048 | 2048 / 0 / 0 |
| 256 | nearest-gated | 512/512 | 512/512 | 2048/2048 | 2048 / 0 / 0 |
| 256 | coupled1 | 4/512 | 1/512 | 550/2048 | 431 / 1617 / 0 |
| 256 | coupled25 | 132/512 | 1/512 | 1264/2048 | 883 / 1165 / 0 |
| 256 | difference | 392/512 | 392/512 | 1565/2048 | 1042 / 1006 / 0 |
| 256 | inferred | 392/512 | 2/512 | 1148/2048 | 593 / 1455 / 0 |
| 256 | hybrid | 392/512 | 392/512 | 1565/2048 | 1042 / 0 / 1006 |

The exact difference rule restores its initial matrix to floating-point tolerance, not necessarily the correct facts: high-load cross-talk already occurs on insertion. The inferred-old rule loses much of the advantage when previous values are decoded from the matrix rather than supplied by an authoritative archive. At this noise schedule, nearest key identification is easy; the hybrid adds abstentions without improving wrong accepts. Do not interpret this as safe identity resolution on natural text.

## Cost and old-value errors

| Load | Archive nbytes | One matrix nbytes | Wrong inferred old values / edits | Alias preparation seconds | Archive update seconds | Exact old-value difference update seconds |
|---:|---:|---:|---:|---:|---:|---:|
| 32 | 128 | 32768 | 0/6144 | 0.001124 | 0.000370 | 0.047567 |
| 64 | 256 | 32768 | 59/12288 | 0.003351 | 0.000477 | 0.091941 |
| 128 | 512 | 32768 | 5902/24576 | 0.013460 | 0.000638 | 0.185140 |
| 256 | 1024 | 32768 | 30487/49152 | 0.091147 | 0.000921 | 0.372911 |

Archive + authoritative difference/hybrid requires both payloads; all share the 262,144-byte vector catalogs. For hybrid reads charge the alias preparation (shared across observations), nearest archive lookup, difference matrix decode and agreement check; for nearest gate charge alias preparation, nearest lookup and gap check. Timings are cumulative across 8 seeds, separate components in one process; do not infer service throughput. Query generation and JSON output are in whole wall time, not attributed per arm. No physical power measurements.

## Verification

Independent reconstruction checked 1,013,760 decisions, matrix hashes, input receipts, and analytical direct reconstruction of the authoritative matrix; seven corrupted receipts were rejected. Candidate 4.771s, peak 32,536 KiB; audit 8.364s; fixed first two seeds repeated byte-for-byte in 1.369s. An additional full eight-seed repeat was also byte-identical (5.043s). [Aggregate receipts](summary.json).

Reproduce with Python and NumPy 2.x, BLAS one thread:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/revision_capacity.py LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/revision_capacity_audit.py LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/revision_capacity.py REPEAT_OUT --seeds 2
```

**Interpretation:** retain authoritative old values and entity identity independently of learned memory; use learned recall or ranking only when it shows value beyond the archive. Next use confusable aliases and external text, with explicit unsupported cases, instead of relying on well-separated synthetic key vectors.
