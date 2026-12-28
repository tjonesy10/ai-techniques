# X428 — bounded SParC candidate expansion

**Negative result: four of seven preregistered gates passed.** The original three candidates covered 1/24 exact final queries on new dialogues; up to 5,000 candidates per dialogue covered 6/24, but top ten still covered just 1/24. The six covered labels were ranked 2, 12, 20, 39, 61 and 199. The broader shortlist did not improve usable coverage. There were no model calls.

## Reproduction and boundaries

See [frozen protocol](../../docs/persistent-worker-sparc-candidates.md) and [registration](preregistration.json). The initial eligibility-only preparation stopped before generating candidates because maximum two per database yielded 19 eligible cases; the published amendment raised it to three, retaining the salt, cohort size and all gates. The new cohort is disjoint from X427. Previous SQL is teacher-forced; current gold is read only by the separate evaluator after manifest generation. Source hashes and acquisition instructions are in the X427 protocol; SHA256 of dev JSON cef2fd558edb6a3824fe4528496a1966fd76a75c05a1d277f50ef6781aab07d8 and Spider archive 00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b.

```sh
python3 -m tools.x428_sparc_candidates /tmp/x428 /tmp/x428/run
python3 -m tools.x428_sparc_audit /tmp/x428 /tmp/x428/run
```

Freeze b1149239d4325b91eac9dabf926490c5f30751e6, Dec 28 2026 07:04:57–07:05:02 UTC. Only hashed case receipts are published; manifest hash is retained separately.

## Outcomes

| Metric | Observed |
|---|---:|
| Distinct new cases | 24/24 |
| Gold executable | 22/24 |
| Old exact top 3 | 1/24 |
| Expanded exact top 1 / 3 / 10 / pool | 0 / 1 / 1 / 6 |
| Old exact top 3 lost in expanded top 10 | 0 |
| Diagnostic execution equality old 3 / expanded 10 | 4 / 2 |
| Candidate execution errors | 4 |
| Pool size range | 1,550–5,000 |
| Generation CPU / audit CPU | 3.400 / 1.236 s |
| Generation / audit peak RSS | 51,848 / 39,188 KiB |

Pool and top-ten gates both required 12/24; the gold executable gate also failed. Two gold execution errors were SQLite OperationalError; they remain in the denominator. Execution equality is a bounded multiset diagnostic that ignores ordering, not semantic equivalence or authorization. Strict canonical SQL identity may miss valid alternative forms. The grammar is restricted to declared foreign keys (only first component of composite FK handled), projection/aggregate choices, simple predicates and ordering; it is not a general SQL compiler. No power measurement or paid compute.

Exploratory inspection after scoring: missing labels included WHERE (11), subqueries (2), ORDER (4), GROUP (2), HAVING (1), JOIN (3), LIMIT (1), AS (3), LIKE (1), AND/OR (2), IN (1); categories overlap and are not causal attributions.

**Next:** stop broad lexical enumeration. Test schema-linked, model-produced typed AST edits or direct proposals with a restricted parser and independent evidence/semantic checks on a fresh disjoint external cohort. Prioritize proposal correctness before ranking; do not repeat X427's forced one-token selection on another low-coverage bank. Keep exact state and authorization gates separate.

Publication checks: 3,658 validated ledger records, preregistration and internal links valid, diff check clean. The reset environment lacked ONNX Runtime/tokenizers; restored the pinned ONNX Runtime 1.21.0, ONNX 1.17.0, tokenizers 0.21.1 and PyArrow 25.0.1 in a temporary test dependency directory. Reran full unittest discovery: 377 tests passed, no skips.
