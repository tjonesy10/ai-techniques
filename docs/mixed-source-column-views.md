# Mixed-source column views

[X453](../runs/X453-heldout-001/README.md) found twelve representation failures before any report could be produced. All were integer-predicate questions over source columns containing both integer strings and other values (e.g. "total", decimal values, missing-data markers). Changing the column's type wholesale either loses evidence or makes the integer operation unavailable.

[tabular_views.py](../runtime/tabular_views.py) is a thin trusted source-ingestion adapter over the existing X452 schema-addressed read-only report boundary. For each declared stable column ID it supplies three independently addressed columns:

- `raw:<id>`: exact decoded source string or null, including empty strings and whitespace.
- `text:<id>`: NFKC, lowercase, whitespace-normalized text; blank becomes null.
- `int:<id>`: integer if normalized text is a complete ASCII signed integer within ±1e9; otherwise null.

No unit-stripping, decimal truncation, implicit zero or guessed conversion. "1.0" and "1 unit" are not integer 1. NFKC deliberately maps fullwidth digits. A numeric SUM excludes nulls, so the signed intent must explicitly mean sum over parsed integer cells, not all values or missing-as-zero. Other numeric types and missing-value explanations require distinct policies. Retain raw source values for audit. The expanded schema hashes policy version, source table, stable column IDs and labels, so column rename or definition change cannot silently reuse old authority; it does not depend on values currently observed. The existing source digest covers the raw cells plus derived columns. A raw-only revision invalidates old receipts even if the result is unchanged. The source file byte hash is independently checked during the external replay; the adapter itself retains decoded cells rather than original file bytes. Projecting into three fields consumes three of the 64 schema slots per original column, so this prototype rejects more than 21 columns, excessive row/cell size and invalid shapes. No silent truncation. Listing every raw/text/numeric option may inflate candidate and storage costs; only a future disjoint proposal test can assess that tradeoff.

## Focused regression, not a new held-out score

Replayed all twelve known X453 failures using the original source hashes and frozen annotated plan meaning. No text ranking was scored, no model invoked and no human consent inferred. The fixture signer explicitly supplied typed corrections. All twelve plans are now in the catalog, 24 actual SQL outputs (initial and raw-only revised snapshot) match the independent original CSV result, all twelve stale receipts and unsigned attempts blocked, raw cells preserved, and repeat exact. The results are [diagnostic receipts](../runs/X453-heldout-001/mixed-view-regression.json), not a new experiment or an amended X453 score. Old X453 gates remain three of six. This validates the narrow observed representation bug; it does not show transfer or better semantic interpretation.

Reproduce after downloading the pinned [X451 sources](../runs/X451-heldout-001/README.md):

```sh
python3 -m unittest tests.test_tabular_views tests.test_x453_squall_schema tests.test_x452_schema_reports
python3 -m tools.replay_x453_mixed_views /tmp/x451/squall.json /tmp/x451/wtq.zip runs/X453-heldout-001/receipts.json
```

Next: a new public source-disjoint table/query cohort with enough SUM questions, rank typed proposals with separate operation/filter/measure evidence and independent validation. Resist adding an expensive judge before addressing the 22 known shortlist misses; compare direct header/value evidence and structured selection on new data. The trusted source API remains separate from untrusted model/tool input.

Validation: 8 focused tests, 456 full regression tests (455 passed, 1 skipped); corpus, preregistration, pinned resources and internal Markdown links all valid.
