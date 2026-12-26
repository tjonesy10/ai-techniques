# X110: dedicated embeddings and train-only decoder normalization

[Protocol](../../docs/embedding-intent-probe-experiment.md) · [Summary](summary.json) · [Audit](audit.json) · [Repeat](repeat.json)

**MiniLM passes the predefined gate.** At 136 labels it achieves 91.55% macro F1 and 95% rare recall vs character TF-IDF 82.54% and 78.33%, respectively. Its 23 MB checkpoint and 1.205 s attributed cold fit/extraction/score cost meet the bounds. The character baseline is about 17× quicker; use only where the quality gain matters.

Layer-15 decoder standardization passes its diagnostic gate: macro F1 19.62% → 64.13% and rare recall 11.67% → 75%. The earlier poorly performing layer was not evidence that the decoder lacked usable intent information. At layer 8 standardized embeddings reach 80.53% macro F1, still below MiniLM. Dedicated small contrastive encoder wins this workload. ModernBERT prefix128 retains macro F1 but loses 6.67 pp rare recall, fails its registered gate; prefix128 compression is not accepted on macro score alone.

## Held-out results

Eight new classes compared with X109, exact 496 train/240 balanced test, two nested label budgets. The underlying public BANKING77 benchmark was previously used; ModernBERT card reports Banking77 classification. Training overlap unknown. No new private holdout or broad generalization claim.

| Labels | Arm | Accuracy | Macro F1 | Rare recall | Common recall | Attributed seconds |
|---:|---|---:|---:|---:|---:|---:|
| 136 | smol8-raw | 0.600 | 0.606 | 0.617 | 0.594 | 21.2101 |
| 136 | smol8-center | 0.658 | 0.666 | 0.600 | 0.678 | 21.2116 |
| 136 | smol8-standard | 0.804 | 0.805 | 0.783 | 0.811 | 21.2109 |
| 136 | smol15-raw | 0.246 | 0.208 | 0.150 | 0.278 | 21.2051 |
| 136 | smol15-center | 0.225 | 0.196 | 0.117 | 0.261 | 21.2094 |
| 136 | smol15-standard | 0.646 | 0.641 | 0.750 | 0.611 | 21.2097 |
| 136 | smolfinal-raw | 0.529 | 0.525 | 0.567 | 0.517 | 21.2099 |
| 136 | smolfinal-center | 0.583 | 0.581 | 0.583 | 0.583 | 21.2095 |
| 136 | smolfinal-standard | 0.696 | 0.697 | 0.667 | 0.706 | 21.2097 |
| 136 | mini384 | 0.917 | 0.916 | 0.950 | 0.906 | 1.2051 |
| 136 | modern768 | 0.892 | 0.889 | 0.900 | 0.889 | 11.4468 |
| 136 | modern256 | 0.887 | 0.884 | 0.850 | 0.900 | 11.4428 |
| 136 | modern128 | 0.892 | 0.889 | 0.833 | 0.911 | 11.4461 |
| 136 | char | 0.825 | 0.825 | 0.783 | 0.839 | 0.0717 |
| 496 | smol8-raw | 0.658 | 0.660 | 0.700 | 0.644 | 21.2140 |
| 496 | smol8-center | 0.833 | 0.833 | 0.700 | 0.878 | 21.2243 |
| 496 | smol8-standard | 0.850 | 0.849 | 0.683 | 0.906 | 21.2222 |
| 496 | smol15-raw | 0.267 | 0.229 | 0.300 | 0.256 | 21.2072 |
| 496 | smol15-center | 0.338 | 0.311 | 0.267 | 0.361 | 21.2190 |
| 496 | smol15-standard | 0.825 | 0.823 | 0.700 | 0.867 | 21.2237 |
| 496 | smolfinal-raw | 0.542 | 0.531 | 0.533 | 0.544 | 21.2237 |
| 496 | smolfinal-center | 0.700 | 0.695 | 0.550 | 0.750 | 21.2256 |
| 496 | smolfinal-standard | 0.767 | 0.762 | 0.567 | 0.833 | 21.2230 |
| 496 | mini384 | 0.946 | 0.946 | 0.950 | 0.944 | 1.2144 |
| 496 | modern768 | 0.942 | 0.942 | 0.933 | 0.944 | 11.4598 |
| 496 | modern256 | 0.917 | 0.915 | 0.867 | 0.933 | 11.4496 |
| 496 | modern128 | 0.917 | 0.915 | 0.867 | 0.933 | 11.4443 |
| 496 | char | 0.854 | 0.853 | 0.717 | 0.900 | 0.1805 |

## Resources

| Model | Checkpoint bytes | Cold setup s | Train extract s | Test extract s | Tokens train/test |
|---|---:|---:|---:|---:|---:|
| smol | 269,060,552 | 0.4403 | 13.9434 | 6.8177 | 7590/3863 |
| mini | 23,026,053 | 0.0944 | 0.7477 | 0.3577 | 8696/4376 |
| modern | 150,336,419 | 0.6729 | 6.9475 | 3.8171 | 9566/4807 |

Smol file bytes are serialized weights, loaded as 134,515,008 float32 parameters (538,060,032 parameter bytes). All decoder variants charge same full forward; extracting three layers at once was shared measured work, not three independent runs. Every neural arm charges all 496 unlabeled train and 240 test embeddings even at 136 labels, transform, probe fit/score. Char vocabulary lower bound includes token bytes, integer index and IDF, no Python-object overhead. MiniLM raw row 1,536 B; full ModernBERT 3,072 B, prefix128 512 B. Prefix truncation lowers code/probe payload, not encoder compute or loaded checkpoint. Candidate 40.445s shell, 36.062s internal, peak 1,380,824 KiB. Separate audit 2.079s, extraction repeat 3.002s; model fetching/setup packages not included in candidate wall. No physical watts or monetary claims.

## Verification

Independent evaluator checked 15 asset hashes, 736 source rows, 40 masked pooling spots, 9,568 reconstructed representation rows and all 6,720 replayed classifier decisions; six corrupted receipts rejected. Separate extraction repeat was bit-exact for all 80 checked representations (16 each from 3 decoder layers and 2 encoders). No independent neural implementation or new corpus. The original author data license and pinned checksums are in protocol and summary; no raw texts/activations or individual row IDs committed.

## Reproduce

Pinned X106 and X99 assets, BANKING77 source per X109. Python 3.12, torch 2.8.0+cpu, transformers 4.56.2, tokenizers 0.22.2, ONNX Runtime 1.24.3, sklearn 1.8.0. Run locally:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 python tools/embedding_intent_probe.py BANKING_DIR SMOL_DIR ENCODER_ASSETS LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 python tools/embedding_intent_probe_audit.py BANKING_DIR SMOL_DIR ENCODER_ASSETS LOCAL_OUT
```

Next: freeze a cross-domain test before adoption; compare small dedicated embeddings under stale/contradictory memory and entity ambiguity, not just classification. No EmbeddingGemma 2 or Gemini service tested.
