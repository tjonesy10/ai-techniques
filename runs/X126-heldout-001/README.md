# X126: compact NLI is useful for ranking, not yet autonomous fact release

**Two of five gates passed.** On new page-disjoint actual source contrast pairs, pinned MiniLM2-L6-H768 FP32 NLI ranked 320/400 correctly (80%), vs fixed lexical pair model 277/400 (69.25%). QUINT8 version 310/400 (77.5%); it falls 2.5 points behind FP32, narrowly missing the registered 2-point gate, but scores inputs much faster. The FP32 gain of 10.75 points does not meet the 20-point gate. Both NLI confidence policies failed the holdout release requirement. The independent classification quality was considerably weaker than pair ranking.

[Protocol and pins](../../docs/compact-nli-revision-protocol.md), [pre-inference digest erratum](../../docs/compact-nli-revision-erratum.md), [registration](preregistration.json), [summary](summary.json). [Official model card](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768), listed SNLI/MultiNLI training (not proof of absence of pretraining overlap). Same pinned VitaminC sources as [X125](../X125-heldout-001/README.md); 200 new calibration, 400 new test groups excluding all previously selected pages, claims, evidence and unique IDs plus prior source-disjoint filtering. Before new selection, 290/1,748 calibration and 3,095/9,801 test groups qualified. Annotated relation to a specific evidence version, not independent ground truth of the world. No chronological order inferred.

## Matched evaluation

| Arm | Pair correct /400 | Independent label correct /800 | Both independent correct /400 | Rank-gated correct / accepted |
|---|---:|---:|---:|---:|
| Lexical Jaccard | 241 | — | — | — |
| Fixed X125 individual relative | 265 | — | — | 0/0 |
| Fixed X125 pair-aware | 277 | — | — | 174/183 |
| FP32 NLI | 320 | 398 | 98 | 223/238 |
| QUINT8 NLI | 310 | 393 | 94 | 203/216 |

Pair rankers are given the one-support/one-refutation comparison contract. Independent NLI emits neutral on 252 FP32 and 265 INT8 evidence inputs; this is neither proof of insufficiency nor a correct binary label here. The stronger-looking FP32 paired rank gate got 93.70% accepted correctness; INT8 93.98%. Neither met 95%. Fixed cheap pair rank gate attained 95.08% with nine wrong and 183 accepted (contrast X125's failed gate on earlier pages); not independent factual verification or a guarantee. Complementary independent-classification gate qualified on neither arm. The FP32 80% pair result must not be mistaken for standalone claim verification.

## CPU and model footprint, batch sensitivity

All 1,200 inputs, identical evidence/claim order, 62,654 nonpadding tokens, 90,792 padded tokens, zero truncation. ONNX CPU batch 8, intra-op 2, inter-op 1, sequential; separate processes.

| Arm | Serialized model bytes | Main peak KiB | Load s | Token s | Forward s | Score total s | Repeat score s |
|---|---:|---:|---:|---:|---:|---:|---:|
| FP32 | 328,649,957 | 671,040 | 1.332 | 0.405 | 52.091 | 52.496 | 29.377 |
| QUINT8 | 82,823,063 | 393,616 | 0.292 | 0.270 | 11.983 | 12.253 | 12.986 |

QUINT8 is about 75% smaller on disk and ~41% lower peak worker RSS. Initial scoring 4.28x faster; repeat 2.26x faster, so do not treat a single timing ratio as stable. Digest verification (1.316/0.227s), setup, source selection (1.796s) and cheap features separate. First pin attempt aborted before inference due a documented transcription error, corrected without changing dataset, thresholds or task. Energy not measured.

Independent token receipts for all inputs and matched-batch forward checks for first eight groups per cohort/variant exactly matched. In **one-at-a-time** scoring of these 32 inputs per variant, FP32 logits matched, but QUINT8 maximum absolute logit difference was **1.301**, with one argmax label flip. Fixed-batch repeat exact logits and decisions for both; dynamic quantized output can depend on batching, so record batch contract and avoid assuming exact reuse across serving configurations.

## Reproduction

Acquire pinned source and checkpoint files; set CPU environment as in X125. Regenerate the prior X125 receipt if needed; it must match hash in protocol. For each of two output folders:
```sh
python tools/compact_nli_revision.py prepare DATA X125/receipt.json OUT
python tools/compact_nli_revision.py worker MODEL OUT/prepared.json fp32 OUT
python tools/compact_nli_revision.py worker MODEL OUT/prepared.json int8 OUT
python tools/compact_nli_revision.py score OUT/prepared.json OUT
```
Then:
```sh
python tools/compact_nli_revision_audit.py DATA MODEL X125/receipt.json OUT REPEAT
```
Independent reconstruction, all 2,400 model evidence receipts, all 600 groups per arm, matched and single-item forwards, threshold/score check, six corruptions. Audit 10.294s peak 660,372 KiB. Original/repeat prepared, FP32, INT8 and score files byte-identical; hashes in summary. Source and model files remain at their pinned providers.

## Design decision

A compact semantic specialist earns a proposal role. It does not earn unconditional release authority. Use source version and explicit dependency checks, keep unresolved items, and selectively route human or stronger review. Next test open-set insufficient evidence (not just binary contrast), calibration by predicted class and separate evidence availability checks.
