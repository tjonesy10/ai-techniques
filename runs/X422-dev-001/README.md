# X422 — actual SQLite snapshot execution receipts

[Protocol](../../docs/analytics-snapshot-receipts.md) · frozen main revision `e7e77c56ab518d3cc333c4258b7538f43da99da6`.

All seven audit gates and exact trace replay passed on 36 synthetic histories. Two connections to a WAL database expose a real concurrent commit between catalog read and query execution, rather than a supplied mock revision. The read-only gateway retains the original snapshot. Acceptance occurs inside a separate BEGIN IMMEDIATE transaction, with a unique request row.

| Outcome | Count |
|---|---:|
| Original consistent query/catalog snapshots | 36/36 |
| Real intervening data commits; stale held | 12/12 |
| Real intervening DDL commits; stale held | 12/12 |
| Current valid acceptance | 12/12 |
| Exact current replay; no duplicate acceptance | 12/12 |
| Same-value authentic wrong-query receipts rejected | 36/36 |
| Cross-request receipt reuse rejected | 36/36 |
| Altered receipt fields rejected | 288/288 |
| Independent audit corruptions rejected | 3/3 |

The independent auditor executes an independent SQLite fixture for each schedule, checking old and new query values and catalog constraints. It recounts recorded acceptance outcomes and row counts; it does not independently replay the gateway's MAC code or observe operating-system durability. Original rows are non-null, so all wrong-plan receipts produce the same number. A scalar-only checker would accept them on original-answer equality, including stale versions (not necessarily equal to the current-data answer). The typed contract is deliberately strict: it rejects different plans even when provably equivalent; X421's independently established equivalence is a separate possible acceptance condition.

Generator: 72 actual gateway COUNT SELECTs, 36 current-value COUNT SELECTs, 24 intervening commits and 12 acceptance commits, plus catalog/metadata/receipt reads, setup and teardown. 0.0510 CPU s/0.0511 wall s. Independent audit including controls: 0.0162 CPU s/0.0162 wall s. Repeat 0.0343 CPU s generator and 0.0089 audit; trace byte-identical. No LLM, remote execution, payment, or energy measurement.

Limits: the HMAC key is a public test fixture; arbitrary Python code could forge receipts. The caller and writer are trusted to advance the data revision on every material change; schema_version alone cannot detect all data changes or database replacement. Nothing here proves production authentication, cross-tenant authorization, remote delivery, or arbitrary SQL equivalence. Next: independent trusted provider revision/identity, invalidate acceptance between revision and delivery, integrate X421 equivalence with actual catalog only, then examine more realistic SQL examples.

Reproduce:
```sh
python tools/x422_snapshot_receipts.py /tmp/trace.json
python tools/x422_snapshot_receipts_audit.py /tmp/trace.json
base64 -d runs/X422-dev-001/trace.json.gz.b64 | gzip -d > /tmp/archived-trace.json
cmp /tmp/trace.json /tmp/archived-trace.json
```

Repository regression after regeneration: 377 tests, 376 passed, one skipped; corpus, preregistration, resource, internal-link and diff checks passed. Initial parallel test pass raced the findings regeneration and failed the scoreboard consistency test; sequential rerun passed.
