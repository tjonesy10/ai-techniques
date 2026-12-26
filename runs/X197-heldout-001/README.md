# X197: actual quantized scientific stance inference

## Decision

**3/6 registered gates passed.** The local pretrained NLI cross-encoder with three selected source sentences obtains 189/339 (55.75%) correct known-source relations, compared with no evidence 135/339 (39.82%), full capped abstract 141/339 (41.59%), and gold selected rationale 84/209 (40.19%, positives only). The latter is diagnostic, not a deployable selector.

At fixed .90 confidence, top3 emits 34 nonneutral proposals; 22 have correct labeled stance, 21 also contain a complete untruncated annotated rationale. Strict precision 61.76%, positive coverage 10.05%. The evaluator can check against annotated evidence retrospectively; an actual agent cannot use unknowable labels to authorize release. Treat this model as a proposal and prioritize semantic review, not standalone fact publication.

## Known-source pairs

All 339 cited pairs from 300 reused SciFact official dev claims, labels {'CONTRADICT': 71, 'NEI': 130, 'SUPPORT': 138}. This new stance task is not an independent heldout corpus. Known source ID only here; end-to-end results separate. The model was not trained or calibrated on SciFact. Base pretraining exposure unknown. No biomedical guidance.

| Mode | correct / pairs | macro recall | complete rationale present | confidence >= .90 signed proposals | labeled stance correct among proposals | strict rationale+stance | effective tokens | truncated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| empty | 135/339 | 36.08% | 0 | 2 | 2 | 0 | 8,280 | 0 |
| full | 141/339 | 38.47% | 33 | 13 | 7 | 4 | 84,261 | 277 |
| oracle | 84/209 | 42.40% | 208 | 38 | 35 | 35 | 21,298 | 1 |
| top3 | 189/339 | 55.66% | 163 | 34 | 22 | 21 | 56,028 | 6 |

Known-source majority class controls would get {'CONTRADICT': 71, 'NEI': 130, 'SUPPORT': 138} correct if always predicting one class. Empty premise runs once per claim, paired label outcomes counted per known pair for a fair quality comparison. Token counts for empty reflect that same per-pair comparison, not actual duplicate runtime. Oracle has positive cases only. Complete rationale count is conservatively zero when any premise truncates; may undercount real prefix coverage.

## End-to-end retrieval plus model

X196's lexical top3-doc × top3-sentence retrieval covered 133/188 positive claims. With the 256-token cap, 132/188 positive claims retain at least one complete annotated rationale. Of these, 59/188 also get correct signed stance; 19/188 also pass the fixed confidence gate. These are annotated positive recall, not global claim verification.

900 retrieved claim-doc pairs total. 686 are outside annotated cited sources; 137 get nonneutral predictions and 28 pass confidence. Such proposals are unjudged rather than automatically false, and cannot be released as established facts based on this benchmark. No labels treated as ground-truth global truth.

## Registered gates

- audit: pass
- coverage: fail
- empty_gain: pass
- full_noninferior: pass
- precision: fail
- tokens: fail

Top3 vs empty accuracy difference +15.93 pp, vs full +14.16 pp. Top3 effective token cost 66.49% of full, down 33.51%. Selective strict precision 61.76% vs 80%; strict coverage 10.05% vs 20%. Conservative hold for all unverified proposals.

## Actual model resource and verification

[Publisher checkpoint](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d), Apache-2.0 per model card; ONNX quint8 AVX2 82,823,063 bytes, model config six layers × width 768. ONNX Runtime 1.21.0, tokenizers 0.21.1, NumPy 2.2.6; CPU 2 intra-op/1 inter-op, batch8 sorted task IDs, max256, premise-first truncation. Fixed exact batch contract matters: previous [X126](../X126-heldout-001/README.md) and [X127](../X127-heldout-001/README.md) found int8 logits can shift under different batching. The X197 revision is distinct, ONNX asset SHA matches X126 published QUINT8 pin. No same-domain FP32 comparator here.

Actual 1,873 sequence pairs in 235 batches, 281,216 nonpadding and 472,411 padded tokens. Total 75.611s first / 75.719s repeat; forward 73.612s / 73.753s, setup load 0.296s, tokenization 1.164s. Peak worker RSS 463,328 KiB. All modes scored jointly, no per-policy isolated speed claim; source retrieval X196 setup separate. No power, money, or human costs measured.

Independent source and token reconstruction for 1,873 model receipts, exact logits from repeated fixed-batch runtime, manual stable softmax and annotation gates, 6 corruptions rejected, audit 1.798s. No independent neural implementation or batch-size invariance claim.

## Reproduce

[Source manifest](source-manifest.json) pins all files; obtain SciFact and X196 exact receipt locally. Model ONNX file comes from pinned publisher path `onnx/model_quint8_avx2.onnx`, local name `model.onnx`. [Registered protocol](../../docs/scientific-stance-quantized-protocol.md), [aggregate audit](audit.json), [timing](timing.json), [repeat](repeat-timing.json).

```sh
python -m tools.x197_run /path/to/scifact /path/to/model /path/to/X196/first /tmp/x197/first
python -m tools.x197_run /path/to/scifact /path/to/model /path/to/X196/first /tmp/x197/repeat
python -m tools.x197_audit /path/to/scifact /path/to/model /path/to/X196/first /tmp/x197/first /tmp/x197/repeat /tmp/x197/audit.json
```

No raw claims, premises, logits or model weights published. Next: use independent held-out source/claim pairs for a source-aware abstention or calibrated reviewer, and count unjudged retrievals separately; no tuning this public dev census into apparent verification.
