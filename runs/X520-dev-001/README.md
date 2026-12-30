# X520 — durable verified multi-stage work

**Six of six gates passed.** An actual local worker now accepts two separately authorized, revision-bound child reports and an arithmetic proposal, checks the full typed dependency chain in a shared transaction, and stores a separate signed-contract-bound composite result. It can be interrupted on either side of commit. This is not a model-inference result; source authority and intent are given by fixture contracts.

Each of two independent 12-history replays:

- 48 correct composite publications/committed records and 48 audited idempotent replays. All four historical records per history retained; 60 child reports and 36 child approvals retained.
- 12 real process exits before commit roll back, 12 after commit recover the exact committed record.
- 72 crafted bad candidates rejected. A **final-number-only** check would accept 60 of 72 even when child evidence was false or absent.
- 36 stale or mixed-version checks held; 48 child-grant revocation/restoration checks held; 12 old parent-contract holds after reapproving a child; 48 parent-grant revocation/restoration checks held. 12 missing-parent-contract checks and 24 malformed/unsigned contracts held.
- Identical non-timing trace and receipt digest across reversed seed order: `338277269394205ca5bc786ad785b3eaf8bb87262c8688420fbab6d7d2991030`.

The independent oracle scans source rows and uses independent operator functions, checking the complete expected report tree. The candidate-driven worker uses actual SQLite SQL and per-row cross-check through the pre-existing schema-report worker. Source v2 has the same numbers as v1; versions prevent stale evidence from being promoted. Separate unit test changes the data, verifying updated computation. Contract and report tables immutable; semantic approval of real natural-language intent, production cryptography, independent live sources and arbitrary DAGs remain unimplemented. Fixture keys are public. One DB writer/transaction is the trust assumption. Cost includes two child checks, parent result and audit, not a model or network. No power claim.

Protocol [X520](../../docs/compound-worker-handoff-protocol.md), preregistration commit `64bc676c856675eec787eec3ff78952527d403e3`. Reproduce `python -m tools.x520_compound_worker runs/X520-dev-001/result.json`; target regression `python -m unittest tests.test_compound_reports -v`; full results in result.json. Next W1/W2 candidate adapter: fresh external report questions with typed multistage contracts independently derived from publisher programs or reviewers, compare lexical specialist and actual bounded model proposal to exact source-assisted baselines; no automatic intent grants. Use this runtime to test execution separately from interpretation.

Verification: 4,472 ledger records, 61 pinned resources, all preregistrations and Markdown links valid. Full suite 559 tests (558 passed, one skipped).
