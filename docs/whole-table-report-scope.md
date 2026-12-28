# Explicit whole-table report scope

[X454](../runs/X454-heldout-001/README.md) had only two SUM cases, even after its later [proposal repair](factored-report-proposals.md). The worker also had no typed whole-table operation. Extend the same read-only boundary to include aggregate queries without predicates; this helps real analytics independently of the evaluation.

The plan remains the closed four-field object:

```json
{"agg":"sum","filter":null,"measure":"int:amount","value":null}
```

Both filter and value must be present and null for whole-table scope. A named column still requires an exact non-null typed literal. Missing fields, malformed filters, unknown columns, null-valued equality and noninteger SUM measures are rejected, never widened. COUNT counts rows, including null cells. SUM excludes null cells, returns null for no numeric values, and preserves signed integers. No general SQL, float arithmetic, or joins are added.

[Schema reports](../runtime/schema_reports.py) executes either a fixed whole-table or parameter-bound equality template in SQLite and compares an independent Python computation. The canonical signed plan distinguishes the two scopes; the same numeric answer does not identify the same intent. Grant, offer, approval, schema, source revision, and report bindings are unchanged. A scope mutation invalidates the signature. This is a fixture boundary, not a deployment authorization model.

[Factored proposals](../runtime/report_proposals.py) now accepts an explicit scope option. The default filtered catalog and ordering are unchanged. The combined catalog exposes both whole-table and equality candidates without assuming either one is correct. Whole-table SUM candidates include declared integer views even when every value is null. A whole-only request may not carry explicit equality literals. Ranking remains a heuristic and is not authority.

## Focused regression

[Tests](../tests/test_whole_table_reports.py) exercise malformed scopes, exact COUNT/SUM with null and negative data, four source revisions (including equal-valued and empty), 12 report publications and replays, tampering, stale receipts, revocation and schema change. Proposed whole and combined top-k plans exactly match a separate exhaustive ordering on three small fixtures; no natural-language accuracy claim. The frozen X452 regression was re-executed and its receipt file matched byte-for-byte (320 exact SQL reports, 704 holds, trace f23ecb34e5b5d7fb53a582c20c9734f71548ac63318c2be29c36bdedafcff5bc). 462 total regression tests, 461 pass and one skip. New scope tests are development controls, not formally verified Rust/Lean correspondence.

## External source readiness (no outcome scoring)

The [pinned BIRD-dev 2024-06-27 mirror](https://huggingface.co/datasets/HAL-9001/bird-dev/tree/837584317bf7e3d86a3f6d257bd5553b7e03e171) contains the original annotations and nested databases. Downloaded 346,207,293 bytes; SHA256 cdd6d19faeb45a23970b98d3ef6c40a87987c95459c2cf12076897a60cf5a630 matches its declared manifest. The mirror lists CC BY-NC 4.0; no source rows or questions redistributed. The original paper is [Li et al., BIRD](https://arxiv.org/abs/2305.03111). The newer [official Mini-Dev](https://huggingface.co/datasets/birdsql/bird_mini_dev/tree/5b256b5a9c17478f06ed6912612e9a14d17065c8) uses corrected annotations, but the corresponding DB package is external. Neither is used as scored data here.

A grammar-only preflight on the 1,534 older BIRD annotations (single unqualified table, COUNT or SUM bare column or star, optional one exact literal equality, including quoted/backtick identifiers) found 14 filtered COUNT and four filtered SUM (10 and two distinct table-operation groups respectively), no whole-table cases. No source SQL was executed, no proposals ranked, no answers evaluated. BIRD is not a sufficiently broad cohort for this narrow grammar. Revisit for richer queries, not repeatedly shrinking the grammar gate.

The [existing Spider archive](https://huggingface.co/datasets/HAL-9001/spider-databases/tree/4a01bbac6520cd35b216db9e1724e5e1ada60aa4) SHA remained exact. Excluding every Spider dev DB and every DB represented in X454 receipts, whole-table grammar matches in train_spider: 181 COUNT (106 distinct table groups), 17 SUM (10). In train_others: 12 COUNT (3), seven SUM (2). These are upper bounds before type, source size and cross-file duplicate checks; no outcome or proposal ranking performed. Freeze a database-disjoint combined scope protocol before executing any original SQL. Report operation and scope strata separately, never give the proposer the gold scope; retain unsupported cases. If the minimum SUM gate still fails, preserve that failure rather than repeatedly adjusting the cohort. WikiSQL is heavily used in this lab and not a fresh dataset.

Next step: a fresh combined-scope cohort from those remaining Spider databases, with actual source SQL execution and independent signed intent controls, then evaluate whether the harder language-routing question merits model use. Do not claim this is unseen by pretrained models or a replacement for full text-to-SQL.
