# X523: durable explicit-dimension calculation publication

**All six frozen gates passed.** This integrates the bounded ordered exact rational graph from X522 with the transactional pattern from X520, adding explicit dimensional metadata instead of guessing units from numeric surfaces. It remains a synthetic development test: a fixture signer supplies the entire approved program and source revision.

| Measure (each traversal) | Count |
|---|---:|
| Exact published/recovered and independently checked reports | 48 |
| Exact idempotent replays | 48 |
| Actual subprocess exits (precommit/postcommit) | 24 / 24 |
| Deliberately rehashed receipt mutants held | 288 |
| Same terminal-number mutants accepted by number-only comparator | 264 |
| Old-source reports held | 24 |
| Of these, data unchanged between versions | 12 |
| Revocation + restoration controls held | 24 |
| Invalid authorizations and preapproval proposals held | 96 |
| Histories with exactly two retained report rows | 24 |

The independent reference computes named Decimal fixture expressions and predeclared units at every intermediate, not from the runtime result. The four templates cover revenue less expense divided by item count, unit price times count plus fee, mass per item times count, and same-currency ratio. Actual process exits before commit cause rollback; after commit produce replayable receipts without a second publication. A candidate cannot change the operator, intermediate quantity, source, task, revision or dimension even when its final number is unchanged. Every current read checks the same source, authorization and receipt transactionally. Current grants cannot revive old contracts after revocation/restoration.

Parent CPU 0.483/0.475 s; child CPU 1.951/1.852 s; wall 2.430/2.324 s, including source writes, authorization, process launch, mutation controls, verification, and cleanup. The normalized digest matched in both traversal orders. This is not a speed comparison against X522's pure function. Candidate timing includes exact verification but not human contract creation; there are no model forwards.

[Protocol](../../docs/durable-dimensioned-dag-protocol.md) and [pre-run freeze](https://github.com/tjonesy10/ai-techniques/commit/661172071d124b7487eb70cc54d8b9ddfd6f43f5). Reproduce from repo root:

```sh
python -m tools.x523_durable_dag runs/X523-dev-001/result.json
python -m unittest tests.test_durable_dag -q
```

This is one local trusted SQLite boundary, not production authentication (the HMAC key is public fixture data). Source writer and database schema must be trusted; no adversarial admin, real currency conversion, external effects, or inferred intent. Explicit dimensional algebra does not establish accounting meaning, unit scale, correct operand choice, or correct source truth. Signed contracts bind whole source revision conservatively, so unchanged-data revisions still require reauthorization. Next test independent source-bound clarification on an external task, compare sparse dependency certificates only under authenticated immutable revision semantics, and use typed stage interfaces in recurrent-specialist experiments rather than rely on hidden-state agreement. No energy measured.

Verification: all corpus (4,481 records), preregistration, resources (61), generated artifacts and link checks passed; full pinned dependency regression 568 tests, 567 passed and one skipped (rerun after dependency installation completed). Git diff check clean.
