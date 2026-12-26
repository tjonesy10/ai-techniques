# X119: real entity matching with title+brand specialists

**Registered outcome:** Unseen lexical F1 0.5106, combined 0.5000, dense 0.3354; no calibrated positive gate qualifies. Source audit failed: seen 35 and half 1664 contaminated pairs; full-unseen zero. All gates fail.

[Preregistered protocol](../../docs/entity-matching-proving-ground.md); [registration](preregistration.json). Actual quantized MiniLM, 12 hand-designed lexical features and regularized logistic regression, source data from the [official WDC Products benchmark](https://webdatacommons.org/largescaleproductcorpus/wdc-products/index.html), 50% corner-case archive pinned in protocol. This is not a reproduction of the paper’s full-attribute methods. Train and validation 2,500 each; test sets 4,500 each. Source records kept local.

## Critical data audit

The original independent verifier failed offer isolation before computing final metrics. The benchmark page advertises separation of offers; this exact downloaded archive and small-split combination did not fully meet that property. No outcomes, thresholds or source rows were changed. Default audit still fails; a separate explicit diagnostic flag completes the numeric audit while retaining the failed source gate.

| Test split | Train offer overlap | Validation offer overlap | Train pair overlap | Validation pair overlap | Rows touching development offers |
|---|---:|---:|---:|---:|---:|
| seen | 0 | 4 | 0 | 0 | 35 |
| half | 110 | 106 | 11 | 10 | 1664 |
| unseen | 0 | 0 | 0 | 0 | 0 |

Full-unseen has zero overlap with train/validation at offer, pair and cluster levels. Its negative primary result remains interpretable. Seen/half metrics are descriptive, not clean held-out evidence; posthoc clean subsets are provided separately in the summary (not gate substitutions). Scope is the pinned archive and member combinations only, not all WDC datasets.

## Results

| Test | Arm | F1 | True pos | False pos | Hard negative false pos | Gated true / false |
|---|---|---:|---:|---:|---:|---:|
| seen | lexical | 0.4649 | 315 | 540 | 540/3000 | 0 / 0 |
| seen | dense | 0.3257 | 472 | 1926 | 1906/3000 | 0 / 0 |
| seen | combined | 0.4547 | 329 | 618 | 616/3000 | 0 / 0 |
| half | lexical | 0.5026 | 343 | 522 | 522/3000 | 0 / 0 |
| half | dense | 0.3254 | 474 | 1939 | 1922/3000 | 0 / 0 |
| half | combined | 0.4913 | 352 | 581 | 580/3000 | 0 / 0 |
| unseen | lexical | 0.5106 | 326 | 451 | 451/3000 | 0 / 0 |
| unseen | dense | 0.3354 | 456 | 1763 | 1754/3000 | 0 / 0 |
| unseen | combined | 0.5000 | 318 | 454 | 454/3000 | 0 / 0 |

Thresholds selected on validation: {'lexical': {'f1': 0.65, 'gate': None}, 'dense': {'f1': 0.35, 'gate': None}, 'combined': {'f1': 0.65, 'gate': None}}. No arm meets validation 98% precision and >=50 true positives; no auto-links, code guard adds nothing. False negatives on gated rows require review, not a verified negative. The lexical baseline wins unseen as well as the descriptive seen/half metrics. Dense cosine alone is weak for distinguishing close product variants.

## Resource boundary and reproducibility

Candidate 12.788s shell, peak 369,500 KiB; 4,391 unique offers encoded in cache, 23,026,053 B quantized MiniLM file, 6,744,576 B actual vector cache and 1,924,000 B for all feature arrays. Split timing and fit/model bytes in summary. No service pricing or watts.

Diagnostic audit verified 18,500 pairs, 240,500 features, probability reconstruction, fitted coefficients, thresholds and six corruption controls; 2.784s. Complete repeat 13.222s: all five receipts byte-identical, IDs exact, max vector delta 0.0. Source split failure preserved in default audit. [Aggregate receipt](summary.json).

Use pinned source archive and [X99 MiniLM assets](../X99-heldout-001/assets.json), Python 3.12, sklearn 1.8, ONNX Runtime 1.24.3:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/entity_matching.py SOURCE_ZIP MINILM_ASSETS LOCAL_OUT
python tools/entity_matching_audit.py SOURCE_ZIP LOCAL_OUT  # expected source overlap failure
python tools/entity_matching_audit.py SOURCE_ZIP LOCAL_OUT --diagnostic-overlap
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/entity_matching.py SOURCE_ZIP MINILM_ASSETS REPEAT_OUT
```

**Recommendation:** Do not treat semantic similarity as entity identity. Use verified identifiers, conflict/ambiguity handling and human review, and audit dataset identity overlap before interpreting accuracy. Next experiment should test explicit authority and clarification under unknown/ambiguous identities, not merely a larger classifier.
