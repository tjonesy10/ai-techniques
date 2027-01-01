# X648 — bind research claims to historical inference receipts

[Protocol](../../docs/claim-inference-receipts.md) · [frozen source identities](../../docs/claim-inference-receipts-pins.json) · [replay receipt](receipt.json) · [implementation](../../tools/x648_inference_receipt_binding.py)

All six gates passed. Replayed **72 original forward records across 36 two-order forced-choice pairs** from X372, recovering all six frontier points and 18 valid typed claims. The underlying model was not run again.

| Backend | Condition | Correct / 6 | Forward CPU seconds (historical) |
|---|---|---:|---:|
| Dory one loop | current | 6 | 263.956336 |
| Dory one loop | none | 4 | 133.140779 |
| Dory one loop | refresh | 6 | 238.038525 |
| Inkling Mini | current | 6 | 1494.004794 |
| Inkling Mini | none | 4 | 997.781288 |
| Inkling Mini | refresh | 6 | 1446.516985 |

The original aggregate-only compiler admitted all 44 deliberately invalid scenarios because their input ledger remained self-consistent: 24 modified ledger records (including changed run or boundary and recomputed claim digests), and 20 absent/substituted raw receipts. Bound admission held all 44; cached admission also rejected all 24 altered point identities. The semantic-only audit caught 14 of 18 present mutated receipts. Four changes (CPU compensation and replaced native hash in each backend) retained structural/aggregate consistency and were caught only by the pinned raw artifact hash. This demonstrates why a verified aggregate is insufficient as proof of provenance.

Five repetitions on the local x86-64 CPU, Python 3.12.16:

- Aggregate ledger parsing and claim evaluation: median 4.056 ms per 18 claims.
- Bound ledger parsing, raw receipt reading, SHA-256, recomputation and claims: median 10.024 ms.
- Claims against already admitted in-memory evidence: median 0.464 ms (excludes admission and parsing, not an equivalent comparison).

Complete experiment process 0.310 s wall, 0.310 s user+system; four targeted regression tests passed. No new inference, independent source-label reconstruction, hardware performance extrapolation, proof of runtime telemetry, or current publication authority. The original X372 labels and prompt digests are historical committed evidence, not freshly authenticated ground truth. The frozen revision and its admission policy are trusted. Mutation controls do not defend against compromise of that trust root.

Reproduce:

```sh
python3 -m tools.x648_inference_receipt_binding /tmp/x648.json
python3 -m unittest discover -s tests -p test_x648_inference_receipt_binding.py -v
```

Next: use admitted receipt identities in the X646 atomic source-generation and authorization fence, including a same-total source substitution between admission and publication.
