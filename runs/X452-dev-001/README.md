# X452: generic schema-addressed local report boundary

All six registered gates passed. Across 64 synthetic histories, a lazy schema/column/value catalog yielded 4,728 candidate plans in total. Listed-only confirmation covers 32/64 by construction; explicit simulated typed correction covers 64/64. The actual SQLite worker produced 320 exact COUNT/SUM reports, including null/negative values; independent raw-row evaluation matched all. 704 held scenarios (11 per history, with pre-grant, tampering, missing column, source freshness, schema reorder, revocation/re-enable, and altered report controls), all 64 schema rebindings, 320 exact report replays and three corrupted trace controls passed. No unauthorized SQL, external effect or real user in the fixture. Source revisions can change while logical intent stays valid, but schema revision invalidates the old approval, even if the result is unchanged; grant reactivation does not resurrect authorization. Text containing SQL-like punctuation is a bound value, not interpolated SQL.

Run:
```sh
python3 -m tools.x452_schema_reports /tmp/x452-repeat
```
First run 2.010 s wall / 1.995 s CPU, peak RSS 14,848 KiB; repeat 2.005 s wall / 1.996 s CPU, cumulative max RSS 15,360 KiB. Includes all local fixture setup, database work, reference checks and controls. Exact repeat SHA f23ecb34e5b5d7fb53a582c20c9734f71548ac63318c2be29c36bdedafcff5bc. Frozen [protocol](../../docs/persistent-worker-schema-plans.md).

Limitations: independent fixture signer knows typed truth; no natural-language model or actual human. Single table, exact equality on typed text/integer, only COUNT and integer SUM; no joins, dates, free-form SQL, or writes. Confirmation and source APIs trusted in same process; no OS isolation or new formal proof; source history retains lineage digest, not historical rows. Candidate memory bounded by lazy enumeration but computation/choice cost not tested at high cardinality. SQLite transactions provide local atomicity, not distributed guarantees; actual crash testing of this new boundary is still needed. This is a prerequisite for external transfer, not evidence that text understanding improved.

Next: freeze disjoint SQUALL questions (e.g. numeric equality or SUM, exclude all X451 table IDs) and map original source to generic schema before ranking; independently validate annotated semantics and answers, compare simple lexical candidates and explicit corrections on all eligible cases. Keep source hashes and held cases. Then support higher-level query templates and crash/Lean correspondence.

Verification: 3,829 ledger records, preregistrations, 55 pinned dataset resources, Markdown links and whitespace check all valid. Three targeted tests passed. Full regression 450 tests (449 passed, one skipped); optional ONNX/tokenizer dependencies installed locally for tests only.
