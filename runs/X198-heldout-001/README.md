# X198: length scheduling accelerates quantized inference but changes decisions

**Verdict:** global length order passes all four resource/aggregate-quality gates and the audit, but fails the separate deployment transparency gate. Window64 passes three resource/quality gates and the audit, fails stance noninferiority and transparency. Changing batch composition is a semantic intervention for this dynamic INT8 model, not a free infrastructure optimization.

## Setup

[Registered protocol](../../docs/quantized-length-batching-protocol.md); registration `8a10bf2bac861f7fa9c35c115afa7606aa0ca4ed`; frozen implementation `9e3cfb004c74dc876d38609dd750f3f0786ed964`. Same X197 1,873 exact source/claim inputs, 281,216 effective tokens, ONNX Runtime 1.21.0 (CPU, 2 threads), tokenizers 0.21.1, NumPy 2.2.6, same 82,823,063-byte model and batch size 8. Three fixed schedules, two independent process repeats, 235 batches per repeat. Retrieval excluded from measured total; source preparation, model load, tokenization, sort, pack and inference included. This is a matched reuse diagnostic, not an untouched accuracy benchmark or an interactive queue simulation.

| Schedule | Padded tokens | Total s (1 / 2) | Peak RSS KiB (1 / 2) | Known top3 stance | Strict accepted precision count | End-to-end stance+rationale | End-to-end gated | Argmax / gate / either flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| lexical | 472,411 | 76.80 / 91.41 | 530,884 / 497,340 | 189/339 | 21/34 | 59/188 | 19/188 | 0 / 0 / 0 |
| global | 282,032 | 42.96 / 62.37 | 458,608 / 441,996 | 194/339 | 24/38 | 56/188 | 21/188 | 150 / 54 / 202 |
| window64 | 306,336 | 47.15 / 55.34 | 455,576 / 476,676 | 181/339 | 23/37 | 53/188 | 20/188 | 140 / 48 / 186 |

Global cuts padded tokens by 40.30% and total wall time by 44.07% / 31.77%; window64 cuts padding by 35.16% and wall time by 38.61% / 39.46%. Global stance improves 189→194 correct (+1.47pp) and verified strict accepted 21→24. Window64 stance falls 189→181 (−2.36pp), failing the 2pp noninferiority gate. Global's 150 stance flips plus 54 confidence-gate flips affect 202 distinct inputs (10.78%). Window64 changes 186 distinct inputs. All 1,873 logits change under either reordering; global max/median absolute logit change 2.8327/0.2252, window64 2.2325/0.2263. Each schedule repeats bit-exactly; original lexical results exactly match X197. Thus changes are systematic with this runtime and scheduling condition; aggregate accuracy can hide per-case instability.

Known-source strict precision remains inadequate for automated release (global 63.16%; baseline 61.76%). End-to-end ungated complete label+rationale actually falls 59→56; 21/188 gated complete claims vs 19 baseline. Uncited positive gated pairs 24/686 global vs 28 baseline; uncited is not necessarily neutral. Neither optimization solves evidence verification or semantic binding. A fixed calibration/precision profile or separately qualified scheduler is required for any deployment; consider per-input quantization, static calibration, or batch-invariant execution where available, measuring full resource cost and drift rather than assuming invariance.

## Verification

Independent reconstruction of every source pair, unpadded token hash, candidate schedule, per-batch padding and all annotation-relative semantic outcomes; 11,238 model receipts and 1,410 batches verified, six deliberately corrupted dispatch/model receipts rejected, all schedules repeated exactly. Audit does not independently implement the neural model. See [aggregate audit](audit.json), [source and implementation hashes](source-manifest.json), and timing JSON files. No raw source data/model/receipts redistributed; no energy or dollar measurement.

Reproduce X196/X197 pinned sources and local receipts, then from repository root (same model/tokenizer/runtime pins):
```sh
for r in 1 2; do
  for p in lexical global window64; do
    python -m tools.x198_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first "/tmp/x198-local/$p-$r" "$p"
  done
done
python -m tools.x198_audit /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x198-local /tmp/x198-local/audit.json
```
