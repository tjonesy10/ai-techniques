# X125: natural-language source changes defeat cheap lexical verification

**All registered gates failed.** Real Wikipedia revision evidence pairs from [VitaminC](https://arxiv.org/abs/2103.08541v1), grouped by exact page/case/claim; one evidence supports and another refutes the claim. A pair-aware specialist improved relative ranking to 567/1000 versus 530/1000 individual-relative and 439/1000 lexical (3.7 points, less than registered 5). A calibration-selected threshold accepted 423/1000, 376 correct and 47 wrong (88.89% versus 90% required). Do not release automatically based on this verifier.

[Protocol and pins](../../docs/contrastive-source-revision-protocol.md), [registration](preregistration.json), [summary](summary.json). Official [dataset](https://huggingface.co/datasets/tals/vitaminc). Annotated source support/contradiction, not current-world truth or temporal ordering. Source text remains local. We excluded synthetic, NEI, incomplete/same-text and repeated groups. Of 11,884 eligible dev and 9,815 eligible test groups, 0 test page/case/unique-ID overlap; one claim and 13 evidence-text overlaps excluded, leaving 9,801 eligible test. Fixed hash-order sample: 2,000 train, 500 separate-page validation, 1,000 test. Both pair orientations scored.

| Policy | Test pairs exact | Ties | Test gate correct / accepted |
|---|---:|---:|---:|
| Claim-only constant | 0 (all tie) | 1,000 | — |
| Lexical Jaccard | 439 | 381 | — |
| Individual logistic relative | 530 | 272 | 0/0 |
| Pair-aware contrast | 567 | 272 | 376/423 |

Individual standalone binary labels: 1,113/2,000 correct. The paired verifier knows there is exactly one support and one refutation; even that extra information did not meet the gates. Threshold 0.70 frozen on separate validation page cohort, no individual gate qualifies. Correlated same-case rows not treated as independent open-world truth.

## Reproduce

Obtain pinned dev.jsonl/test.jsonl under ASSETS. Python 3.12.16, NumPy 2.3.5 and scikit-learn 1.8.0. 
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/contrastive_source_revision.py ASSETS /tmp/x125-original
python tools/contrastive_source_revision_audit.py ASSETS /tmp/x125-original
python tools/contrastive_source_revision.py ASSETS /tmp/x125-repeat
cmp /tmp/x125-original/receipt.json /tmp/x125-repeat/receipt.json
```
Candidate 2.179s, peak 299,052 KiB (selection 1.506s, features 0.500s, fit 0.022s, scoring 0.106s); audit 0.943s peak 165,172 KiB; repeat 1.995s. Independent source grouping, 100 test pair features and all 3,500 paired score/orientation receipts, frozen calibration and six deliberate corruptions checked. Deterministic receipt SHA-256 `2886d4ed53ec117ff13b657b2776eb4c04abf892d9ea752386fe3efffcf36f59` exactly repeated. No watts.

## Implication

Typed-state verification works when dependencies are explicit; natural text requires a capable semantic reader, and uncertain source changes must hold or request review. Pair discrimination might be useful for targeted review, not fact release. Next evaluate a small pinned NLI checkpoint trained on a different corpus, comparing confidence and paired exactness on a separately registered sample.
