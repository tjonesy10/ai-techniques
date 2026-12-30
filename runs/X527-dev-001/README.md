# X527: paired language-to-regex source split integrity

[Protocol](../../docs/regex-language-admission-protocol.md) frozen at `8824bace26d71708fee0b63b50b644ebe53986c8` before measurement. This is an external dataset admission audit, not a model benchmark. Clone [DeepRegex](https://github.com/nicholaslocascio/deep-regex/tree/096490db7f4b0394fbb46b914cb35a0aa1cba29c) at the pinned revision; run `python3 -m tools.x527_regex_split <source-root> runs/X527-dev-001/result.json`. No upstream code executed or source text redistributed. Dataset README explicitly declares MIT; license and all four data files verified by SHA-256. The original paper [1608.03000](https://arxiv.org/abs/1608.03000) used grammar-generated targets and human paraphrasing, not independently written gold for each text.

All six preregistered gates passed ([raw results](result.json)). 10,000 matched pairs, 20,000 descriptions, 9,648 distinct exact target strings, 4,855 eligible pairs under the restricted grammar. Union-find and independent graph traversal agree on all 10,000 memberships in both directions; 9,212 components, largest 18. Exact replay digest `363419d5560c40ddaf77de945e6615380a976fe4dc52f42dce616fabf7bac9f1`. Three injected integrity failures rejected per replay.

| Split | Heldout descriptions | Heldout rows sharing paired description in dev | Heldout rows with normalized prompt in dev | Heldout rows with exact target in dev |
|---|---:|---:|---:|---:|
| Independent variant-row hash | 3,947 | 3,153 | 168 | 3,207 |
| Pair-row hash | 3,924 | 0 | 174 | 204 |
| Connected identity group | 3,936 | 0 | 0 | 0 |

Connected grouping retains 8,032 development / 1,968 heldout pairs (3,896 / 959 under the restricted grammar). Among normalized prompts, 172 of 9,767 Turk keys map to multiple exact target strings; zero of 9,863 generated keys have multiple strings, but 350 of 19,420 keys across both variants do (maximum 14). These are collision flags, not proven contradictory labels: different strings can denote the same language; different paraphrases can be ambiguous, erroneous or overly broad, and matching a published regex is not necessarily matching intent. The paired generated text is not independent supervision for its heldout human paraphrase.

The source is usable for **reference-program interpretation** with these groups as a lower-bound leakage barrier. It is not yet suitable for unqualified correctness or novelty claims. Because an exact target-disjoint pool excludes string-identical targets by construction, nearest-neighbor retrieval alone is insufficient as a generative baseline; compose reusable operators from development examples, compare a cheap source-only grammar strategy, and test actual Dory/Inkling where available. Build a bounded regular-language compiler/equivalence checker and independent reference, account for dialect and equivalent-language overlap before freezing a scoring cohort. Keep all 959 eligible candidate holdout pairs unscored until that test is registered. Do not use this audit's counts to infer generalization.

No model, training, semantic-equivalence or human-adjudication results. No power measurement. 

An additional regression exposed that the independent traversal consumed a one-shot iterator twice; materializing the order fixes the iterator interface. Both original full-dataset audits already used reusable lists. Re-execution preserved all outputs and digest. Audit CPU 0.835/0.915 s, wall 0.836/0.915 s, excluding file read/parse and result write; no semantic classifier timing.

## Verification

Three focused regressions passed. Full pinned-dependency suite: 580 tests, 579 passed, one skipped. Corpus (4,531 records), resources (61 pinned dataset entries), preregistration, derived findings/frontier/site, Markdown links and diff checks passed.
