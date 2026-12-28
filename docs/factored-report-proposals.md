# Bounded report proposal ranking

The [X454 error analysis](../runs/X454-heldout-001/README.md) exposed two structural defects rather than a need for another costly language-model evaluation. The old proposer materialized every observed equality predicate crossed with every active integer measure, and refused catalogs larger than 100,000. It also could not express an explicit literal absent from the source; the corresponding zero-count report is perfectly valid.

[report_proposals.py](../runtime/report_proposals.py) separates these defects from natural-language intent:

- Preserve the same raw/integer views, lexical ordering, and canonical tie-break as X454. Never replace raw equality by normalized matching or infer an enum alias.
- For each predicate and aggregation, the best measure is known from the question and header alone. Precompute the best k active integer measures; find the top k group representatives with a bounded heap. Only their best k members can be in the global top k. COUNT groups have one member. Select the final top k from at most k² candidates, retaining no full Cartesian pool.
- This is exact under the **existing lexicographic ranking**, not arbitrary interactive or learned scoring. If a group's best member loses to k other group representatives, every member of that group loses to those same k distinct plans. Within any retained group, members below its top k cannot reach global top k. Canonical serialized measure ordering breaks ties identically within a fixed predicate.
- The scan still reads each source column and its distinct literals; source size, query, explicit list (eight) and returned options (eight) are bounded. Work scales with predicate groups, not predicate × measure products. Source validation and tokenization costs remain. Do not advertise a full-query throughput gain without measuring it.
- A caller may supply an explicit typed predicate even on an empty table. The input is a proposal only, not a claim of observed facts or permission. Reject unknown, malformed, wrong-view or wrong-type literals. The existing source/schema-bound confirmation and fixture signer authorize any report independently; a source revision invalidates the old report.

## Retrospective regression

All 51 previously supported X454 cases preserved identical ordered top-five options versus exhaustive ranking. Case 6809 had 30,938 predicates, 154,690 Cartesian plans, 61,876 scanned representatives and 11 finalists. The factored method returned the exact exhaustive top five, including the intended plan. Case 5209 had no observed predicates at all: a typed literal supplied by the original annotation as a **simulated explicit user correction** yielded a one-candidate proposal and the correct count zero. This does not demonstrate automated literal extraction.

Both repaired cases produced the correct original and revised SQL values (238 and 0), with unsigned and stale reports held. Independent source SQL was executed in read-only SQLite. Repeat trace digest 5cc05f1d70ae18e5a2f9c5df23dad7fe041f8d63ff8f98978da396f7b1cae513. Regression CPU 7.629 seconds includes archive, source and exhaustive controls; not a standalone speed comparison. No new held-out cohort, no model, no actual user, no changed X454 gates or scores.

Reproduce using the same SHA-pinned Spider archive as X454:

```sh
python3 -m unittest discover -s tests -p test_report_proposals.py
python3 -m tools.replay_x454_factored /tmp/x454/spider.zip /tmp/x454-repair.json
```

[Machine-readable regression](../runs/X454-heldout-001/factored-proposal-regression.json).

Next: use this reusable proposer in a separately frozen external cohort with sufficient SUM cases. Consider a typed whole-table aggregation scope (distinct from equality; no arbitrary SQL) if datasets do not supply enough single-equality SUMs. Keep operation, filter, output and literal decisions distinct. For the five X454 top-five misses, seek actual source documentation or user-confirmed mappings, rather than retroactively memorizing abbreviations. Evidence of proposal quality does not authorize a report.
