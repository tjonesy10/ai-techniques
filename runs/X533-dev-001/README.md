# X533 — Behavior-diverse candidate banks

**Result:** all six frozen integrity gates passed. Neither view met the separate adoption criterion. A larger source-only ranked bank helped human descriptions, but replacing ranked entries with behaviorally diverse entries made both views worse.

## Reproduction

Protocol: [X533](../../docs/regex-diverse-bank-protocol.md), published before scoring at `424ff0a725e7c694e36ac7e94822561ab9f93673`. Use the MIT-licensed NL-RX data at [pinned commit](https://github.com/nicholaslocascio/deep-regex/tree/096490db7f4b0394fbb46b914cb35a0aa1cba29c), without executing upstream code.

```sh
git clone https://github.com/nicholaslocascio/deep-regex.git /tmp/nlrx
git -C /tmp/nlrx checkout 096490db7f4b0394fbb46b914cb35a0aa1cba29c
timeout 600 python3 -m tools.x533_regex_diverse_bank /tmp/nlrx runs/X533-dev-001/result.json
python3 -m unittest discover -s tests -p test_regex_diverse_bank.py -v
```

Source-only template proposals; 72 new language classes in the frozen semantic split, two descriptions each. These are offline reference-oracle labels, not human clarification. No model forward or power measurement. 58 classes remain untouched.

## Outcomes

| Description | Bank | Pool contains gold | Bank contains gold | Correct singleton | Wrong singleton | Empty | Labels |
|---|---|---:|---:|---:|---:|---:|---:|
| Human | Ranked 5 | 50 | 41 | 41 | 16 | 15 | 396 |
| Human | Ranked 10 | 50 | 46 | 46 | 12 | 14 | 410 |
| Human | Diverse 10 | 50 | 38 | 38 | 17 | 17 | 408 |
| Generated | Ranked 5 | 57 | 57 | 57 | 9 | 6 | 421 |
| Generated | Ranked 10 | 57 | 57 | 57 | 8 | 7 | 422 |
| Generated | Diverse 10 | 57 | 56 | 56 | 11 | 5 | 425 |

No multiple survivors. Both 10-candidate arms had 689 human and 692 generated total members. Pool construction examined 3,821 distinct rendered candidates, rejected 18 invalid and collapsed 1,207 aliases. Every contained reference survived as the correct singleton under the six-label budget. Diversity lost nine correct singletons and increased wrong singletons by eight relative to rank10. The complete 20-candidate pool still omits 37/144 references, so selecting a better subset cannot solve the missing-family problem alone.

Per stream: 2,596 pool/reference products (2,378 short Python checks), 13,657 selected-bank pair products (13,297 short checks), 2,482 oracle labels (2,247 short Python checks), and 73 valid counterexamples to wrong singleton outcomes. Zero mismatches or replay/budget errors. Reverse receipts identical: `08dd4bf096bb58995273afe893e8c143d3f37eaf116f14dfa32a3b2add200b57`. Exact equivalence is only of the admitted regular-language grammar, not of intended meaning.

Full wall 103.41s/CPU 103.32s, partition 41.64 CPU s, first proposal 46.27s, cached reverse 0.68s, first eval 7.13s/reverse 7.60s. Allocation overhead 0.56s; first bank evaluation 0.53/1.88/1.46 CPU s rank5/rank10/diverse10, excluding common pool audit and selection. No economic adoption: lower evaluation cost is not useful when fewer correct and more wrong outcomes result. No claim that 20-slot pool construction is needed for the rank5 control in deployment.

## Decision

Keep ranked candidates, canonical de-duplication and bounded boundary probes as diagnostic tools; no automatic intent release. Behavior diversity on sparse candidate-generated probes is not a substitute for semantic relevance. Even rank10 + challenges leaves 20 incorrect unique answers. Do not tune these heuristics on the scored cohort. Move next to durable unresolved-state handling and explicit source-bound candidate revision, or a fresh mechanism that can introduce a genuinely new candidate family, not another diversity sweep. Recurrent compiled banks remain optional and must beat exact tables before runtime adoption.

Machine-readable metrics and checks: [result.json](result.json).

Regression: 597 unittest cases with pinned requirements plus jsonschema 4.26.0, 596 passed and one skipped; three new targeted tests passed. Corpus 4,571 records, 61 resources, preregistration, derived outputs, links and diff checks passed.
