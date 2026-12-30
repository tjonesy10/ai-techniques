# X537 — source binding ambiguity is mostly missing table evidence

[Preregistered protocol](../../docs/conversation-source-binding-audit.md); [result](result.json). Retrospective pinned ConvFinQA development archive, 421 rows, no published answer fields accessed by the evaluator. X536 admitted only uniquely sourced table operands; this diagnostic decomposes the first qualification failure, rather than letting a model select guessed addresses.

| Source-only observation | All dialogues | X536 ambiguity subgroup |
|---|---:|---:|
| Numeric operand occurrences | 2,623 | 1,247 |
| Exactly one matching table cell | 1,662 | 335 |
| Multiple table candidates | 171 | 171 |
| No table candidate | 790 | 741 |
| Missing-table with one prose mention | 571 | 542 |
| Missing-table with multiple prose mentions | 97 | 97 |
| Missing-table with no recognized prose mention | 122 | 102 |

161/196 ambiguous-or-missing dialogues contain missing table operands, 39 contain duplicate table candidates and six contain both. 639/741 missing-table literal occurrences in this subgroup have at least one exact prose-number mention (86.2%). These are **candidate occurrences, not distinct facts, recovered dialogue tasks or correct source locations**. A single prose numeral can still refer to a different quantity or unit; no inference or publication is admissible on numeric equality alone. 48/1,490 turns were grammatically unsupported and excluded as whole turns from the literal census.

### Verification and costs

All six frozen audit gates passed. Across each forward/reverse replay, independently parsed Decimal cell addresses matched scans and reverse index on all 2,623 literal occurrences. 1,063 text span checks reconstruct the exact observed numeric value, but do not audit prose extraction recall. All 171 missing-duplicate-address, 1,833 wrong-address and 1,833 wrong-value controls rejected per replay. Sorted receipt digest matches exactly (39ecdda53a250603b35625bc5207e8f987231a13706cfa59b1cf492d5bc9a5e0).

Index build+lookup CPU 11.38 ms vs repeated scan 16.35 ms; reverse 9.80 vs 16.61 ms. Passes narrow 10% economic gate on both processing orders. Index contains 4,471 per-row keys across 4,983 table addresses; memory footprint not measured. This timing excludes shared source parsing, audit, prose indexing, full durable authorization and model inference; not an end-to-end gain or a reason to rebuild the existing worker on index performance alone. Total audit wall 0.53/0.40 s; no energy measurement.

### Architecture decision and next experiment

The largest next candidate-source expansion is prose spans, not a better duplicate-cell ranking strategy. Build typed source locations (table coordinate or immutable text span), preserve evidence lineage and semantic/units limitations, then acquire independent address annotations before scoring an actual text-to-source proposer. Record prior dialogue references and never infer same-intent source identity merely because the numeral recurs. Missing or ambiguous binding stays held. This is a natural extension of the durable worker's source contract and not a new trained model or neural specialist result. Avoid opening the same development answers as a new holdout. The archive schema contains `qa.gold_inds`, `qa.ann_table_rows`, and `qa.ann_text_rows`; their actual coverage and correspondence to conversational turns still require separate preregistered source review. Do not call question-level support a per-operand location label.

Reproduce using the source archive at [author-pinned commit](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), checksum `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:

```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 240 python3 -m tools.x537_source_binding_audit /tmp/convfinqa.zip /tmp/x537-result.json
python3 -m unittest tests.test_x537_source_binding -v
```

Publication checks: 607 repository tests (606 passed, one skipped), three targeted tests; corpus 4,600 records across 14 ledger files, 61 resources, valid preregistration, derived findings/frontier/site checks and Markdown links; clean whitespace diff.
