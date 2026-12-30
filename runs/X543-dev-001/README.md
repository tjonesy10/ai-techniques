# X543: exact source-address qualification on TAT-QA

Frozen protocol: [annotated source addresses](../../docs/annotated-source-addresses.md), implementation published at `d60b634e860257cac611d03d197640dcb0a7f335` before scoring. Public TAT-QA test_gold, previously used in X173 for row/paragraph retrieval; new coordinate-level evaluation, not a pristine test. Only aggregate counts and hashes are persisted.

## Results

Five of six integrity gates pass. Both forward and reverse scan all 277 documents and 1,663 questions; 1,002 have nonempty fully supported numeric address mappings, 658 have at least one unsupported mapped coordinate, and three are empty. All 8,579 runtime candidates materialize exactly. One independently enumerated source-span discrepancy fails gate two. The runtime recognizes the interior digit in a legal citation of the form `Article 50(2)`, while the independent regex consumes the entire parenthesized candidate then rejects its left boundary. This leaves numeric meaning unresolved; the frozen results retain the discrepancy. Do not treat either scanner as semantic authority.

| Matched shortlist | Complete exact mappings | Individual address hits / 1,855 | Value-only false complete |
|---|---:|---:|---:|
| Flat top 1 | 72 / 1,002 | 312 | 2 |
| Flat top 5 | 496 / 1,002 | 972 | 24 |
| Source-local top 1 | 129 / 1,002 | 588 | 5 |
| Source-local top 5 | 756 / 1,002 | 1,464 | 32 |

The local ranker increases complete top-five coverage by 25.95 percentage points (49.50% to 75.45%), beating the 3-point proposal-only gate. In 193 eligible questions, an unannotated address has the same numeric value as an annotated address; 270 constructed substitutions preserve the numerical set while changing the exact mapped address set. These are annotation-relative counterexamples, not proof that all alternative addresses are semantically wrong. Forward and reverse counts, scores and digest match exactly. CPU 5.663/5.805 s; elapsed 5.672/5.810 s. Timings include both rankers and validation; no isolated ranker speed or energy inference.

**Decision:** no runtime adoption: the integrity gate failed. Local lexical rank may be useful as a proposal generator; it is not authority and still misses 246 fully supported questions at top five. Next explicitly adjudicate ambiguous numeric spans, then evaluate independently annotated addresses inside the durable receipt runtime, including same-value revisions and wrong-address substitutions. No model or answer-generation test.

## Reproduction

Pinned authors' [TAT-QA repository](https://github.com/NExTplusplus/TAT-QA/tree/870accc41953dcde885aabeb963d94aabdc0fbc3), SHA-256 `c4d08418359c1d76468dec420ee748a37f48c06b63cb8ec2766f19d5d314b597`.

```sh
curl -fL https://raw.githubusercontent.com/NExTplusplus/TAT-QA/870accc41953dcde885aabeb963d94aabdc0fbc3/dataset_raw/tatqa_dataset_test_gold.json -o /tmp/tatqa-test.json
timeout 420 python3 -m tools.x543_annotated_addresses /tmp/tatqa-test.json /tmp/x543-result.json
python3 -m unittest tests.test_x543_annotated_addresses -v
```

[Machine-readable output](result.json).

Publication verification: 621 tests (620 passed, one skipped), 4,622 corpus records and 61 pinned dataset resources; preregistration, derived artifacts, Markdown links and whitespace checks passed.
