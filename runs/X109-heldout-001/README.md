# X109: sparse probes on real text activations — negative result

[Registered protocol](../../docs/text-activation-sparse-probe-experiment.md) · [Summary](summary.json) · [Audit](audit.json) · [Extraction repeat](repeat.json)

**The TopK SAE fails the registered quality gate.** Its reconstruction explains 99.874% of held-out variance, yet its 136-label macro F1 is 10.45%, below dense (15.04%) and random TopK (21.03%). Rare recall is 37.5% versus 35% dense and 32.5% random; the +5 pp random threshold is met at the reported precision but macro F1 fails. The simple character classifier achieves 84.37% macro F1 and 75% rare recall without transformer extraction. Do not adopt the sparse code for this task.

## Held-out intent classification

Same 160 balanced public held-out texts and 136/496 nested support labels, 496 unlabeled activations for representation fitting. Rare labels are induced by train support; not real prevalence. No raw text or activations committed.

| Labels | Representation | Accuracy | Macro F1 | Rare recall | Common recall | Probe fit s | Probe prediction s |
|---:|---|---:|---:|---:|---:|---:|---:|
| 136 | dense | 0.212 | 0.150 | 0.350 | 0.167 | 0.0100 | 0.00039 |
| 136 | pca | 0.212 | 0.150 | 0.350 | 0.167 | 0.0032 | 0.00013 |
| 136 | projection | 0.206 | 0.139 | 0.350 | 0.158 | 0.0025 | 0.00011 |
| 136 | random | 0.225 | 0.210 | 0.325 | 0.192 | 0.0099 | 0.00025 |
| 136 | topk | 0.188 | 0.105 | 0.375 | 0.125 | 0.0095 | 0.00025 |
| 136 | l1 | 0.194 | 0.114 | 0.375 | 0.133 | 0.0093 | 0.00029 |
| 136 | l1-top16 | 0.200 | 0.134 | 0.350 | 0.150 | 0.0094 | 0.00034 |
| 136 | char | 0.844 | 0.844 | 0.750 | 0.875 | 0.0565 | 0.00028 |
| 496 | dense | 0.231 | 0.135 | 0.350 | 0.192 | 0.0169 | 0.00024 |
| 496 | pca | 0.231 | 0.135 | 0.350 | 0.192 | 0.0046 | 0.00012 |
| 496 | projection | 0.225 | 0.124 | 0.350 | 0.183 | 0.0048 | 0.00012 |
| 496 | random | 0.256 | 0.238 | 0.225 | 0.267 | 0.0332 | 0.00039 |
| 496 | topk | 0.212 | 0.095 | 0.375 | 0.158 | 0.0269 | 0.00025 |
| 496 | l1 | 0.219 | 0.106 | 0.375 | 0.167 | 0.0269 | 0.00029 |
| 496 | l1-top16 | 0.225 | 0.138 | 0.350 | 0.183 | 0.0276 | 0.00024 |
| 496 | char | 0.844 | 0.837 | 0.600 | 0.925 | 0.1558 | 0.00054 |

## Resource accounting

Model 134,515,008 parameters / 538,060,032 float32 parameter bytes. Setup 0.694s and extraction 18.295s for all 656 inputs (9469 tokens); all-layer standard forward, no partial-forward speedup.

| Representation | Fit s | Encode all s | Dictionary bytes | Mean test nnz | EV |
|---|---:|---:|---:|---:|---:|
| dense | 0.0000 | 0.00000 | 0 | 576.00 | n/a |
| pca | 0.0588 | 0.00058 | 149,760 | 64.00 | n/a |
| projection | 0.0000 | 0.00034 | 147,456 | 64.00 | n/a |
| random | 0.0000 | 0.00630 | 3,544,320 | 16.00 | 0.12790 |
| topk | 1.9761 | 0.00501 | 3,544,320 | 16.00 | 0.99874 |
| l1 | 1.4797 | 0.00391 | 3,544,320 | 95.33 | 0.99901 |
| l1-top16 | 1.4797 | 0.00772 | 3,544,320 | 16.00 | 0.64693 |

TopK estimated sparse index/value payload 96 bytes vs 2,304 dense bytes (4.17%); actual candidate uses dense arrays, no sparse speedup measured. Encoder alone 1,772,544 bytes; full dictionary 3,544,320 bytes. Ignoring row overhead, encoder amortizes its extra footprint after about 803 stored codes, full dictionary after about 1,606. Model and probe storage additional (per-arm coefficients in summary; char vocabulary overhead not measured). L1/top16 share fit; do not double-count. Probe fit timing includes test normalization/vectorization; prediction timing is classifier only. Full candidate 28.473s shell, peak 1,214,724 KiB. No USD or watts.

## Verification and limitations

Independent source re-grouping excluded 29 cross-split and 3 conflicting groups (counts may overlap), checked 656 source rows, 8 pooling spots, 4,592 representation rows, replayed all 2,560 classifier decisions, six corrupted receipts rejected. Separate process repeated 16 extraction rows bit-exact. Audit does not independently train SAE weights or prove causal feature interpretation. Single model/layer/pooling, single seed, small induced-skew subset of a previously used public publisher split. Weak dense baseline makes preservation alone unconvincing; high global explained variance cannot establish semantic utility. Next: register train-only per-coordinate whitening or alternative layer/pooling and compare a genuine embedding model with the lexical baseline, without tuning on this test.

## Reproduce

Use pinned X106 model/runtime and original BANKING77 data checksums in summary. With those assets in local directories, run:

```bash
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 python tools/text_activation_sparse_probe.py BANKING_DIR MODEL_DIR LOCAL_OUT
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 python tools/text_activation_sparse_probe_audit.py BANKING_DIR LOCAL_OUT
```

Do not commit local arrays or receipts containing source IDs and digests.
