# X254: applicability classifier reduces uncertain releases but misses confidence gate

[Protocol](../../docs/one-cell-applicability-protocol.md). Official PACIFIC training strict executor candidates:1,308 (345 correct-proxy,14 known wrong,949 unsupported/unknown). Grouped fit1,063 and cal245, 285/60 positive respectively, disjoint exact source digests from validation. Validation is the previously scored X253 corpus (development reuse). All1,982 turns replayed; frozen strict executor produced **183** proposals,53 correct-proxy,3 known wrong,127 unknown. (The frozen protocol's prose said180; 53+3+127=183; counts, gate and evaluation are unchanged.) Unknown is not necessarily wrong financial answer, but cannot be established under the contract. Score every emitted candidate, not just the eligible 85 turns.

| Policy | Established correct | Known wrong | Unsupported/unknown | Total proposals | Supported precision | Correct retention of 53 |
|---|---:|---:|---:|---:|---:|---:|
| Strict-all | 53 | 3 | 127 | 183 | 28.96% | 100% |
| Head rule | 26 | 2 | 67 | 95 | 27.37% | 49.06% |
| Question model raw | 22 | 2 | 24 | 48 | 45.83% | 41.51% |
| Source-aware raw | 25 | 2 | 25 | 52 | 48.08% | 47.17% |
| Question calibration | 0 | 0 | 0 | 0 | undefined | 0% |
| Rich calibration | 9 | 1 | 2 | 12 | 75.00% | 16.98% |
| Hold all | 0 | 0 | 0 | 0 | undefined | 0% |

The richer policy selected threshold .81 from calibration, where 12/13 accepted were correct-proxy (92.31% precision). It reduced validation unknown proposals 127→2 but recovered only9/53 correct strict candidates and included one known wrong plus two unsupported. Precision75% and correct retention16.98% both miss registered90% and25%. Question-only selected abstain-all. **2/3 gates (independent audit and repeat); adoption gate failed.** Treat even high-confidence routes as provisional suggestions. This is more stringent than the prior narrow eligible-only precision: unsupported outputs count as not independently established. A source-aware confidence estimate is not a contract or actual answer verifier.

Independent reconstruction of frozen X253 strict receipts and X251 lexical transforms plus separate threshold census: 366 validation scores,490 calibration scores,1,281 decisions, six corruptions rejected; model and receipt bytes identical on repeat. Both models combined200,456 bytes serialized. Candidate CPU2.113s including strict processing all fit/validation examples, feature generation and artifact writes; fit CPU .017/.027s, scoring .006/.011s respectively. Peak RSS179,392 KiB excluding data acquisition/audit/repeat. No physical power measured; no external API.

Next study should be on a different task/source or explicitly machine-checkable applicability contract rather than tuning against this validation set. Bind task type and requested computation as reviewed input before invoking exact execution; a small learned classifier may propose it but not authorize it. No raw data, weights, or per-item receipts published.
