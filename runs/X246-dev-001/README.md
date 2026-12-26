# X246: actual later filing observations and coherent as-of scope

**6/6 gates passed.** A latest coherent filing request is not interchangeable with a historical accession or the most recent complete filing. In the pinned data, later observations changed the target accession for 60 of 96 cutoff requests. Of those, 33 were complete and 27 were missing required roles. Coherent latest releases 68 valid sets and explicitly holds 28 incomplete sets; cached original, per-role newest and complete-filing fallback produce incorrect source scope.

32 X243 anchors × 3 fixed filed-date cutoffs = 96 retrospective queries, six roles per query. Four public companyfacts snapshots contain 121,652 numeric observations. No new dataset or untouched holdout claim. The target is the most recently filed 10-K containing the exact annual net-income period; it must support all six roles within that same accession. This is a defined intent, not the only sensible user query.

| Policy | First cutoff valid / invalid / hold | +370 days valid / invalid / hold | Final cutoff valid / invalid / hold |
|---|---:|---:|---:|
| Cached original | 31/0/1 | 3/28/1 | 1/30/1 |
| Newest per role | 31/0/1 | 32/0/0 | 5/27/0 |
| Latest complete filing fallback | 31/0/1 | 32/0/0 | 5/27/0 |
| Coherent latest accession | 31/0/1 | 32/0/0 | 5/0/27 |

At +370 days, 29 of 32 targets changed; all 32 target inventories were complete. Of 28 stale cached sets, **23 had exactly the same six values as the correct latest filing**, five had different values. Another previously incomplete cached set held even though latest became complete. At final cutoff 31 targets changed and 27 target inventories were genuinely missing role(s), zero conflicts. Newest per role filled 27 incomplete targets by mixing accessions; latest-complete fallback filled those by using earlier filings. Neither satisfies this declared coherent-latest request; both may be useful if the user explicitly asks for those other contracts. Four stale cached sets had the same values as the five complete latest targets. In total coherent policy has zero invalid releases and zero false holds; other policies make 112 invalid releases across their counterfactual tests (58 + 27 + 27), not observed real-world agent failures.

## Audit and resources

Independent SQL selects exact candidate accession lists per cutoff and reconstructs every policy package and source accession, scope and values. 96 query/384 policy outcomes agree; six corrupted records rejected; repeat receipt digest exact. [Summary](summary.json), [protocol](../../docs/sec-asof-filing-scope-protocol.md), [source API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces). Post-import parse 0.763 s, index 0.218 s, generation/scoring ~0.0116 s; peak RSS 168,908 KiB. No remote inference, source acquisition/audit/repeat omitted from candidate cost. Only aggregate results and receipt digests published. No financial guidance.

**World model implication:** stable task ID must differ from a revision-specific evidence/request ID. Preserve the historical accession and mark it as such. A latest-as-of operation needs explicit period, cutoff semantics, newest source selection and complete inventory; do not silently substitute earlier or cross-accession values. This is retrospective filtering by filing metadata from current pinned API bytes, not a reconstruction of the API at historical dates. Next issue a verified active root for each successive real observed filing and exercise atomic correction/restatement/hold against cached historical candidates, keeping old receipts accessible without reporting them as current.
