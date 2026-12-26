# X160 — collision-aware shared memory on subword tokens

**All registered gates pass.** The frequent-pair reservation benefit transfers from bytes to a locally trained 1,024-token byte-level BPE representation. The primary table is half the size of the separate tables, uses 10.6% fewer model-plus-dictionary bytes, and improves held-out next-token prediction in all three new seeds. This is a same-corpus representation transfer, not an independent text corpus or a production language-model test.

[Registered protocol](../../docs/ngram-subword-transfer-protocol.md) • [audit](audit.json) • [X158](../X158-heldout-001/README.md)

Pinned WikiText-2 publisher raw-v1 files. Train BPE on training rows only; two independent tokenizers and all three split arrays have identical hashes. 4,254,523 train /445,470 validation /504,654 test subword tokens. Tokenizer derivation wall 8.43s and 7.42s repeat, fit 2.66s/2.34s; preprocessing mandatory for all arms and excluded from model fit, not erased from end-to-end cost. 512×8×64 training, 3 paired seeds 101/109/127, 2 exact full repeats, 14 independently fit models and 3,670,016 training predictions; 8,192 heldout test tokens each. Same three-layer D48 tiny causal architecture, new BPE output dimension; new token windows, same corpus. Model and tokenizer weights/state not published.

| Arm | Test NLL ↓ | Val NLL ↓ | Table bytes | Dict bytes | Model + dict bytes | Test colliding input occurrence | Mean fit + dict s | Batch1 forward median ms (seed mean) | Peak process KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| separate | 4.79393 | 4.84147 | 196,608 | 0 | 871,552 | 99.63% | 4.988 | 0.808 | 338,240 |
| shared_1536 | 4.80851 | 4.85184 | 98,304 | 0 | 773,248 | 97.52% | 4.887 | 0.845 | 337,592 |
| reserved768 | 4.77363 | 4.83221 | 98,304 | 6,144 | 779,392 | 78.10% | 5.247 | 0.855 | 337,719 |
| reserved1152 | 4.76957 | 4.82081 | 98,304 | 9,216 | 782,464 | 73.25% | 4.739 | 0.797 | 338,067 |

Primary reserved768 NLL −.03488 vs shared1536 (paired −.03437/−.03498/−.03530), −.02030 vs separate (all seeds improve). Table −50% vs separate, dictionary +6,144 bytes, aggregate parameter+dictionary −10.57%. Heldout occurrences assigned to collision-sharing rows 97.52% → 78.10%; training 100% → 78.54%. Skew is less concentrated than byte pairs; unique reservation still helps, and reserved rows never collide with other observed keys. Fit+dictionary +7.4% vs shared, below 25% floor. Peak RSS essentially unchanged (+0.04% vs shared). Batch-one full context forwards median ~.855ms vs .845ms shared; this is not KV-cached decode or serving throughput. Reserved1152 exploratory further improves NLL and fit in this small sample, but not a preregistered winner.

Independent accounting checks all 14 model receipts, two derived token manifests and source hashes, optimizer/table/dict bytes, train/test pair assignments, loss sums, causal probe and repeat; 10 corruptions rejected. Repeat initial/final model and sample hashes exact. Runtime is a shared CPU measurement, peaky framework memory separate from parameter bytes; no power or dollar measurement. Frequency reservation is a practical next experiment because it improves quality at fixed learned memory capacity, not because a generic N-gram table alone obviously scales.

**Next:** independent text corpus or code/token workload, wider/longer model, compare exact frequency reservation vs a frequency-aware multi-hash collision treatment at matched lookup storage. Test actual memory-life serving and cache behavior only when a relevant inference stack exists.

```sh
python -m tools.x160_prepare SOURCE PRIVATE_A OUT/tokenizer-a.json
python -m tools.x160_prepare SOURCE PRIVATE_B OUT/tokenizer-b.json
# verify matching tokenizer and split digests before training
python -m tools.x160_run PRIVATE_A OUT/tokenizer-a.json OUT/separate-101.json separate 101
# all four arms across 101,109,127 and repeat shared_1536/reserved768 seed101
python -m tools.x160_audit SOURCE PRIVATE_A OUT
```
