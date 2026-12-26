# X243: complete scope certificates with real structured facts

**7/7 gates passed.** An explicitly declared inventory and source-bound certificate rejected all 353 invalid packages while preserving all 31 complete requests. Individually correct links were not enough: that baseline accepted 65 invalid packages, including a genuine incomplete source inventory, 32 role omissions and 32 duplicate-role packages.

Four public SEC companyfacts JSON snapshots (four SHA256 pins in the [protocol](../../docs/sec-closed-scope-certificate-protocol.md)); 121,652 numeric US-GAAP observations; 32 fiscal-year anchors across four companies at fixed 2017–2024 end-year selection. Six requested roles per anchor, exact accession/unit/period/start-state and source revision. 31 uniquely populated source requests, one missing role, zero genuinely conflicting source requests. No company performance or investment conclusions.

| Policy | Valid accepted | Invalid accepted | Valid rejected | Invalid rejected | Precision (constructed mix) |
|---|---:|---:|---:|---:|---:|
| Numeric membership | 31 | 321 | 0 | 32 | 8.81% |
| Exact individual source link | 31 | 65 | 0 | 288 | 32.29% |
| Complete inventory certificate | 31 | 0 | 0 | 353 | 100% |

There were 32 of each of 12 registered variants (384 total); canonical packages include one genuine source-incomplete request. All 64 same-number substitutions (32 wrong tag, 32 wrong accession) passed membership and were rejected by scoped-link and complete policies. Other controls included wrong unit, wrong period, unknown versus not-applicable start, stale snapshot, wrong source ordinal, and wrong value. The membership-only baseline rejected only the 32 changed-number proposals. The complete gate required exactly six distinct requested roles and unique values in the full pinned source scope.

## Verification and resources

Independent SQLite census rebuilt the 121,652 source facts, selected all 32 requests using SQL window functions, checked source completeness and every policy decision across 384 proposals, verified availability and structure of the same-number mutations, and rejected six corrupted receipts. Repetition produced the identical receipt digest. [Aggregate results](summary.json), [official SEC API source](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

Local post-import times: ~0.548 s JSON parse, ~0.230 s source indexing, ~0.0104 s controlled proposal generation, ~0.00358 s scoring all three policies (full certificate component 0.00162 s). Peak process RSS 168,884 KiB. Source download, independent audit and repeat excluded from candidate timings; report does not assert cost or power superiority. Remote endpoint is mutable: exact external replay requires the pinned snapshot bytes, which are not redistributed here. No LLM or model inference.

**Limit:** These are supplied standardized labels and controlled corruptions of a closed six-role request. The oracle is an independent implementation of declared rules, not human independent validation of financial truth or a measure of real agent error frequency. A missing source role isn't zero, absent in nature, or not applicable. No genuinely conflicting source value sets occurred; synthetic conflicts and concurrent revision races need separate evaluation. Natural-language request scoping and source-inventory authority remain open. Next test compact independently attested per-request scope projections against full source indexing, including mutation, replay and stale revision controls.
