# X250: compact learned branch ranker fails to beat fixed focus reliably

**3/5 registered gates passed.** A tiny 21-feature classifier does not earn its added training and source budget on the previously unscored official Abg-CoQA validation split. Retain the simpler polarity-aware baseline from X249 for this workload.

Train: 740 ambiguous turns after dropping one exact matching validation story turn; 1,540 possible reply branches, 623 exact-anchored candidates used for fitting, 9,599 candidate blocks including 830 positive. Validation: 130 ambiguous turns, 266 reply branches, 104 with exact text anchors, 37 disjoint pairs. No X249 test rescoring. Author-supplied clarification and lexical anchors, not actual answer generation.

| Policy | Top1 branch /104 | Top1 pair /37 | Top3 branch /104 | Top3 pair /37 | Top3 cross-branch contaminated pairs /37 | Top3 selected normalized words |
|---|---:|---:|---:|---:|---:|---:|
| BM25 history | 16 | 0 | 30 | 1 | 15 | 15,711 |
| BM25 polarity | 35 | 5 | 54 | 11 | 17 | 15,936 |
| Learned logistic | 36 | 4 | 59 | 12 | 18 | 17,921 |

The learned ranker adds only one correct top1 branch while losing one paired success. Top3 increases branch hits by5/104=4.81 percentage points, just under the 5-point gate; it also selects 12.46% more normalized source words. Cross-branch contamination increases from17 to18 of37 (within the registered 5pp tolerance). A longer retrieved set can contain alternate evidence without resolving the intended scope. Both quality gates fail; do not tune post hoc. The absolute anchored coverage remains too low for unconditional release.

Model 1,464-byte JSON; local fit 0.384s wall, parsing both JSON files0.253s, validation with all three policies0.137s, total process CPU0.781s, peak RSS168,492KiB. Shared component times include all features/policies, not a standalone per-policy speed estimate. Independent source census, feature replay and coefficient scoring check all15,141 candidate scores/798 ranking decisions; six corrupted receipts rejected; model and receipts identical on a separate repeat. [Summary](summary.json).

Reproduce with the [official pinned data](https://github.com/MeiqiGuo/AKBC2021-Abg-CoQA/tree/3fce317899212847c22e8a6d74dcb0f1b3cb4b56/abg-coqa), see [protocol](../../docs/clarification-learned-branch-protocol.md) for SHA256. No third-party code execution, generated model is plain JSON. Source, raw receipts and weights stay local.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x250_branch_learned <train-json> <val-json> /tmp/x250-first
python -m tools.x250_branch_learned_audit <train-json> <val-json> /tmp/x250-first
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x250_branch_learned <train-json> <val-json> /tmp/x250-repeat
cmp /tmp/x250-first/model.json /tmp/x250-repeat/model.json
cmp /tmp/x250-first/receipts.json /tmp/x250-repeat/receipts.json
```

Next: a separate external financial conversation benchmark where clarification need is labelled rather than assumed. Answer-scope evidence and whether to ask are distinct tasks; do not reuse X249 or X250 as untouched evaluation.
