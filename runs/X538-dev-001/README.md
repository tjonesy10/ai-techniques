# X538: supporting facts narrow source ambiguity, but not completely

[Preregistered protocol](../../docs/turn-evidence-annotation-audit.md) and [actual result](result.json). The publisher provides turn-level supporting facts, rather than exact operand-to-cell/span annotations. The pinned ConvFinQA archive has 1,490 turn rows; the full source/program multiset matches the 421 dialogue rows exactly. All supporting-fact keys were valid. No execution answer fields were read by the evaluator.

| Numeric operand occurrences | Full source | Restricted to annotated supporting rows/lines |
|---|---:|---:|
| No candidate | 122 | 136 |
| Exactly one | 2,122 | 2,377 |
| Multiple | 379 | 110 |
| Total | 2,623 | 2,623 |

Of the 379 ambiguous full-source occurrences, the supporting-fact restriction resolved 258 to a single candidate, removed all candidates for 11, and left 110 ambiguous. Three previous singletons also lost their only candidate. Restricted evidence covered 1,802 table-only, 670 prose-only and 15 mixed candidate sets; 136 remained empty. All numeric operands obtained a unique restricted candidate in 1,277 of 1,438 recognized turns with at least one numeric literal. Another four recognized turns had no numeric literals; 48 unsupported programs were held.

This is useful for building a development contract bank. It is not evidence of model reasoning or exact source semantics: the candidate set may still pick the wrong meaning, and the published support is not an independent annotation of each operand. No automatic authority follows from uniqueness.

All six frozen audit gates passed. Direct supported-parent scans agreed with full-index intersection on 2,623 sets per replay, with 2,623 exact cell/span reconstructions, 2,487 omission, 2,487 wrong-value and 328 out-of-parent controls rejected. Reverse digest matched `8708da7a9070f2b93f5aec61f026a841ed719fcf52e236316d49859b22ce3e8d`. Wall time 0.74/0.67 s. Prose extraction shares the X537 regex, so independent direct scanning checks set selection and exact value, not extraction recall. No economic or power claim.

Next: introduce explicit typed source paths with raw-span hash and document revision, then compare a small externally annotated contract bank against independent semantic address checks. Keep the 136 empty and 110 unresolved occurrences as negative/clarification controls instead of forcing an answer. No public numeric answers accessed, no raw excerpts retained in repository.

Reproduce with the [pinned archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), SHA256 `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:

```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 240 python3 -m tools.x538_turn_evidence /tmp/convfinqa.zip /tmp/x538-result.json
python3 -m unittest tests.test_x538_turn_evidence -v
```

Publication: 610 tests (609 passed, one skipped), three targeted regressions; 4,603 corpus records, 61 pinned resources, all preregistration, derived artifact, Markdown link and whitespace checks passed.
