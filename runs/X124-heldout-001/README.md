# X124: new rules invalidate old reasoning even when the old proof survives

**All registered gates passed.** Six archived real Public Suffix List rule documents changed by 2,077 additions and 1,080 removals after the first snapshot. A cache tracking only previous winning rules returned 16,116 stale answers including proof; complete potential-rule dependency tracking returned 192,810/192,810 exact and re-evaluated 78.52% fewer queries than a full rebuild.

[Protocol with source pins](../../docs/versioned-rule-dependencies-protocol.md), [registration](preregistration.json), [machine-readable summary](summary.json). Official [PSL format and algorithm](https://github.com/publicsuffix/list/wiki/Format). ASCII non-punycode projection only; source rules are real, query strings are retrospective deterministic combinations of rule labels and synthetic prefixes. This is **not** full PSL conformance, domain safety/ownership advice, or live network scanning. No DNS or HTTP requests to any tested domain.

## Real source change

| Cutoff | Projected rules | Added | Removed |
|---|---:|---:|---:|
| 2021 | 8,644 | Initial | 0 |
| 2022 | 8,741 | 203 | 106 |
| 2023 | 9,000 | 294 | 35 |
| 2024 | 9,105 | 682 | 577 |
| 2025 | 9,236 | 449 | 318 |
| 2026 | 9,641 | 449 | 44 |

460–466 nonprojection entries per earlier snapshot (457 in later two) excluded; all rule sets reconstructed exactly from added/removed events. The fixed query inventory contains 32,135 synthetic domain strings and 192,810 paired queries over six cutoffs.

## Correctness and work

| Policy | Wrong suffix/domain | Wrong incl. proof | Query evaluations | Rule probes | Invalidation work |
|---|---:|---:|---:|---:|---:|
| Full re-evaluate | 0 | 0 | 192,810 | 1,711,806 | 0 |
| Stale first | 24,461 | 25,295 | 32,135 | 285,301 | 0 |
| Prior winner removal only | 16,062 | 16,116 | 35,319 | 310,836 | 160,675 cached-winner scans |
| Complete potential rule index | 0 | 0 | 41,422 | 377,936 | 9,752 touched postings |

Dependency index includes 86,941 possible exact/exception/wildcard keys and 285,301 postings, including nonexistent rules. The complete policy re-evaluates a query whenever an added or deleted rule could match it. A new more-specific matching rule can overturn an unchanged previous proof. Merely recording observed successful evidence is not sufficient for valid reuse.

The complete policy's query processing took 0.224s plus 0.214s one-time index construction, versus 0.834s full re-evaluation (47.5% lower combined); repeat 0.173s + 0.137s vs 0.620s. Raw input parsing shared 0.140s; these are small isolated timings, not a general latency claim. Index space and scan/posting costs are real tradeoffs, not a free optimization.

## Reproduce and independently check

Obtain six exact source files `ASSETS/YEAR.dat` using pins in the protocol.

```sh
python tools/versioned_rule_dependencies.py ASSETS /tmp/x124-original
python tools/versioned_rule_dependencies_audit.py ASSETS /tmp/x124-original
python tools/versioned_rule_dependencies.py ASSETS /tmp/x124-repeat
cmp /tmp/x124-original/receipt.json /tmp/x124-repeat/receipt.json
```

Candidate 2.912s peak 121,896 KiB; independent regex source parser and separate tuple-label oracle audit 2.255s, peak 326,076 KiB; repeat 2.288s. All 771,240 arm decisions, operation counts, source deltas and six corruptions checked. Deterministic receipt SHA-256 `b911a5fd91b02c271fdad25914df8a001bfcf213d4990eb837838c783d035b19` exactly repeated. No redistribution of source or full receipts. No model inference, actual human review, cost in USD or watts.

## Long-term work implication

The world model must track what *could* change an answer, not only what already justified it. For symbolic rule scope, negative dependencies can be exact and inexpensive to check. For open-ended text, those dependency sets must be proposed, tested and explicitly bounded. This experiment has real rule churn and exact semantics, not open-ended general intelligence.
