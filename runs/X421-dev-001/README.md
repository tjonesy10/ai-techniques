# X421 — schema-bound COUNT equivalence

[Protocol](../../docs/count-equivalence-contract.md) · frozen main revision `c10ad1f6d95bb1cc4e928053ad777e8d662a4183`.

All seven gates passed. Across four schema variants and 225 ordered query pairs each:

| Current-schema outcomes | Count |
|---|---:|
| Same answer on one all-non-null row | 468 |
| Proven equivalent, including identical queries | 134 |
| Proven equivalent but different query slots | 74 |
| Disproven by an independently executed singleton witness | 766 |
| Coincident base matches disproven | 334 |
| Unknown | 0 |

All 1,800 stale-revision or false-nullability proposal cases were held as unknown. The checker does not infer constraints from observed rows. A COUNT over a table is a sum of per-row indicators; the proof compares normalized conjunctions rather than relying on finite execution examples. The independent auditor enumerated the empty table and all allowed single rows over NULL, 0, 1, using actual SQLite constraints and queries. These partition the admitted predicates; they are not a proof about arbitrary statements. Three deliberately corrupted receipts were rejected. Exact receipt replay passed; audit counts and gates repeated.

Generator: 2,700 receipts, 1,800 actual base SELECTs, 0.0210 CPU s, 0.0210 wall s. Independent audit (including mutation controls): 0.0239 CPU s/0.0239 wall s. Repeat generator 0.0271 CPU s and audit 0.0180 CPU s. Main independent audit executes 435 single/empty-table query evaluations; no new LLM inference, energy measurement or paid compute. Timings cover local Python work and SQLite, not interpreter startup or repository operations.

This is synthetic, restricted COUNT syntax, not a new WikiSQL holdout. Schema identity is a toy revision/nullability pair supplied by a trusted caller, not authenticated live catalog evidence; no runtime proof of a signed schema, reliable concurrent DDL, SQL dialects/coercion, joins, or authorization. A different proof's schema revision must not be silently reused. Next: obtain nullability and actual schema revision inside the trusted read-only query gateway; bind query, scope, execution snapshot and result receipt, test stale or concurrent revisions and replay.

Reproduce:
```sh
python tools/x421_count_equivalence.py /tmp/count-receipts.jsonl
python tools/x421_count_equivalence_audit.py /tmp/count-receipts.jsonl
base64 -d runs/X421-dev-001/receipts.jsonl.gz.b64 | gzip -d > /tmp/count-archived.jsonl
cmp /tmp/count-receipts.jsonl /tmp/count-archived.jsonl
```

Repository regression: 377 tests, 376 passed, one skipped; corpus, preregistration, resource, internal-link and diff checks passed.
