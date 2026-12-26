# X248: Can a cheap text specialist route temporal ambiguity?

**4/5 registered gates passed; the selective-route quality gate failed.** This is a fresh external source for the lab, not a new dataset or official benchmark split. On author-labelled [TempAmbiQA](https://aclanthology.org/2024.findings-emnlp.562/), simple word and word+character classifiers improve binary ambiguity classification but are not safe as automatic scope gates.

Pinned [author dataset release](https://huggingface.co/datasets/Bhawna/TempAmbiQA/tree/ba7839ca206d7b68d4d5322e8c286b649d8da587) contains 8,162 rows (3,879 ambiguous); exact normalized question hashing puts 4,933 fit, 1,613 calibration, 1,616 trial rows in disjoint groups. One exact duplicate remains within a group. No tuning on trial labels; possible shared source/paraphrases. The published paper's BERT and LLM search results use different methods/evaluation splits; we do not compare them as matched runs.

| Trial policy | Correct routes | Ambiguous routes | Correct holds | False holds | Accuracy | Route precision |
|---|---:|---:|---:|---:|---:|---:|
| Majority label | 874 | 742 | 0 | 0 | 54.08% | 54.08% |
| Literal year | 75 | 19 | 723 | 799 | 49.38% | 79.79% |
| Word logistic | 660 | 285 | 457 | 214 | 69.12% | 69.84% |
| Word+character logistic | 656 | 265 | 477 | 218 | 70.11% | 71.23% |
| Both calibration-selected policies | 0 | 0 | 742 | 874 | 45.92% | undefined |

Calibration found **no** threshold achieving at least 95% route precision with 30 accepted calibration questions, so both registered policies hold every trial case. The richer model's unrestricted 265 wrong routes remain unacceptable as a source-scope authority. The baseline with explicit dates even misroutes 19 of94 questions. No answer or user clarification is attempted here.

Local measured fit wall 0.095/0.419s, artifacts 96,431/470,537 bytes, trial score wall 0.0129/0.0642s respectively. Combined process peak RSS 204,656 KiB including both models/imports. These are batch component timings, not total question-answering cost. Independent raw-source split census, coefficient dot-product/sigmoid replay and all 19,374 policy decisions (6 × 3,229 calibration/trial rows); six corruptions rejected and exact repeat. [Summary](summary.json).

Reproduce after fetching the pinned JSON with SHA256 e71fa96f389e45d73c61915461f9b0b3f6207e956fd5b3eb72d19c66cfee9942 using existing test dependencies:

```sh
python -m tools.x248_temporal_route /tmp/TempAmbiQA.json /tmp/x248-first
python -m tools.x248_audit /tmp/TempAmbiQA.json /tmp/x248-first
python -m tools.x248_temporal_route /tmp/TempAmbiQA.json /tmp/x248-repeat
cmp /tmp/x248-first/receipts.json /tmp/x248-repeat/receipts.json
```

Next: test whether retrieval of source revision alternatives and explicit candidate scope choices can resolve ambiguity, without allowing a model to authorize a release. This dataset does not identify which dates or versions resolve a particular question; use a separate independent labelled task for that. See [preregistered protocol](../../docs/temporal-ambiguity-routing-protocol.md).
