# X98 development run: rare-write retention

**Registered gate failed.** Rare-write length256 exact full state: exact overwrite 384/384 (100%), last16 replay 27/384 (7.03%), vanilla 68/384 (17.71%), gated 32/384 (8.33%). Dormant-only exact: exact384, window27, vanilla83 (21.61%), gated43 (11.20%). Gated worse than vanilla in every seed at length256 and lost 1.82pp at length16; extra gate nearly doubled payload and more than doubled warm latency (13.10 vs 5.98ms per 128 sequences). Learned models still managed volatile state better than dormant state. Prefer exact structured state for known write semantics; a longer sequence alone does not establish memory retention.

Frozen [design](../../docs/rare-write-retention-proving-ground.md). Registration 062fb2edaaf51ae8277a63892a87bdb72827bdac; implementation 7841af2fe09d8d175f1371975dca607748cbcf51.

| Length | Arm | Full exact /384 | Dormant exact /384 | Volatile exact /384 | Full bits /3072 | Dormant bits /1536 | Volatile bits /1536 | Warm batch ms |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 16 | exact | 384 (100.00%) | 384 (100.00%) | 384 (100.00%) | 3072 | 1536 | 1536 | 0.0535 |
| 16 | window16 | 384 (100.00%) | 384 (100.00%) | 384 (100.00%) | 3072 | 1536 | 1536 | 0.0538 |
| 16 | vanilla | 318 (82.81%) | 377 (98.18%) | 323 (84.11%) | 3001 | 1529 | 1472 | 0.3007 |
| 16 | gated | 311 (80.99%) | 376 (97.92%) | 319 (83.07%) | 2996 | 1528 | 1468 | 0.7675 |
| 64 | exact | 384 (100.00%) | 384 (100.00%) | 384 (100.00%) | 3072 | 1536 | 1536 | 0.2295 |
| 64 | window16 | 20 (5.21%) | 20 (5.21%) | 379 (98.70%) | 2288 | 757 | 1531 | 0.0548 |
| 64 | vanilla | 150 (39.06%) | 185 (48.18%) | 295 (76.82%) | 2723 | 1279 | 1444 | 1.2464 |
| 64 | gated | 77 (20.05%) | 104 (27.08%) | 295 (76.82%) | 2555 | 1113 | 1442 | 3.5431 |
| 256 | exact | 384 (100.00%) | 384 (100.00%) | 384 (100.00%) | 3072 | 1536 | 1536 | 0.9478 |
| 256 | window16 | 27 (7.03%) | 27 (7.03%) | 378 (98.44%) | 2326 | 796 | 1530 | 0.0543 |
| 256 | vanilla | 68 (17.71%) | 83 (21.61%) | 313 (81.51%) | 2500 | 1040 | 1460 | 5.9762 |
| 256 | gated | 32 (8.33%) | 43 (11.20%) | 292 (76.04%) | 2306 | 868 | 1438 | 13.1040 |

Three paired seeds, 128 episodes each. Dormant = four addresses written only once in first eight events; volatile = four addresses eligible for continued updates. At length256 a dormant bit has not been refreshed for at least 248 steps. Exact last-write state is 8 bytes, replay payload 16 uint8 event bytes (excluding pointer), vanilla 14,656 parameter bytes +256 state, gated 27,200 parameter bytes +256 state. Width and optimizer updates matched; model parameter count and computation not matched. Warm timing median of seed medians (five forward batches per seed) from supplied stream.

Candidate 9.538s including training, audit 0.624s incl. tamper controls, deterministic repeat 9.150s; cumulative child peak RSS 30928 KiB. Finite difference 6 directional checks before train, max absolute error 5.53e-12. Independent reverse last-write oracle and alternate einsum recurrence verified 4,608 final vectors / 36,864 bits, dormant masks and metrics; six corruption controls rejected and byte-identical repeat. Gradient directional check is local, not independent optimizer reimplementation. Receipt SHA256 `56a74d324a68d5eedf514f0125dc9ba3462120c48c62a9f793d298f9058c9385`.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/rare_write_retention.py /tmp/x98.json /tmp/x98-timing.json
python tools/rare_write_retention_audit.py /tmp/x98.json
cat runs/X98-dev-001/receipt.part*.gz.b64 | base64 -d | gzip -d > /tmp/x98-archived.json
sha256sum /tmp/x98-archived.json /tmp/x98.json
```

## Limits and next actions

Authored explicit eight-bit task, all registers written in first eight events, randomly selected four volatile; on average dormant bits unbiased, no real text, transformer, GRU, or continual-learning reproduction. One optimizer, three paired seeds, one width, short training length16; gate parameters and arithmetic not matched to vanilla. No tuning. Initial dense state labels expose all training register values at every step. Exact state enjoys supplied semantics; no evidence on ambiguous real-world observations. Last16 reads supplied history and does not pay input storage beyond 16 bytes. Timings exclude delivery/human review, array payload excludes runtime, indexing and input buffers. No power measurements.

The correct engineering response is to store explicit facts in a verified external memory, not scale the hidden state solely to rescue this benchmark. Consider a new interface test in which observations are ambiguous, with a learned proposal parser plus verified write contract, matched against a simple parser or classifier. Preserve the dormant case as a required regression fixture for any future latent memory candidate.
