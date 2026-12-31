# X589: publication identity prevents directory-only leakage

Protocol [X589](../../docs/causal-publication-identity.md); preregistration d0ab69966283d75c5c38f56cba460f6d2a3668ae, implementation freeze 7432c957ccea2a9cf62a010e711e70747dfe5289. Reuse X588 immutable catalog and metadata-only exclusions. The previous X588 mechanical split is invalid and remains preserved for diagnosis; this is a new metadata grouping, not a new held-out model experiment.

## Observations

- All 85 publisher bibliography hashes exactly match X588; 69 distinct declared DOI requests to Crossref's public registry, 68 succeeded. One DOI (10.1111/ajps.12214) returned HTTP 429 after one retry; no further attempt. Metadata acquisition 96.692 s wall. Root software/documentation MIT license does not establish rights to all third-party data.
- 77 directories matched normalized title, first author family and year within one explicit registry year of publication. Two title/year matches failed first-author family check (10.1111/j.1540-5907.2012.00617.x and 10.1086/694396); one DOI lookup unavailable, five DOI fields unresolved. Do not assume these are necessarily wrong source papers; strict parser/ordering differences can induce holds. No fuzzy rescue.
- Merge exact prior components and both declared/returned DOI and title keys regardless of admission. 139 directory components become 127, of which 61 quarantined (54 textbook components included), 66 provisionally eligible. Fresh qualification: eight components, 14 rows; reserve: 12 components, 19 rows; unassigned: 46 components, 76 rows. Quarantine: 65 rows. The exact DOI collision that invalidated X588 is now joined.
- All six **mechanical** gates pass: pinned hashes, full disposition, exhaustive independent graph traversal, 8/12 group separation, schema and false-identity/split/unresolved-admission mutation checks (two unit tests), byte-exact repeat. Independently reconciled receipt digests against acquired files. No claims of blind evaluator, independent human audit, pretraining disjointness, or semantic source certainty.
- Crossref work records list a license field for 39 directory receipts, not evidence of dataset rights. **No model scoring yet.** Permission and source identity must not be conflated. No underlying observations, reference identification JSON, estimation code, effect labels, or powers measured.

## Reproduce

Inputs pinned in [X588](../X588-dev-001/README.md). `python -m tools.fetch_x589 runs/X588-dev-001/bibliography-audit.json INPUT_DIR` (public pinned bibliography files and Crossref metadata only; registry can change, compare digests, not raw bytes in repo). Then:

```
python tools/x589_identity.py runs/X588-dev-001/manifest.json runs/X588-dev-001/bibliography-audit.json INPUT_DIR > manifest.json
python tools/audit_x589.py runs/X588-dev-001/manifest.json runs/X588-dev-001/bibliography-audit.json manifest.json
python -m unittest discover -s tests -p test_x589_identity.py -v
```

Manifest SHA256 1c2eb15028815097d0585aec7da4a3ba6ab249f5a23fca697c767135c01262a9; repeated byte-identically from captured local metadata. Local projection CPU .074s; independent graph audit .082s; not a performance comparison. [Acquisition receipt](acquisition.json), [identity/group manifest](manifest.json), [audit](audit.json). No raw publication text or benchmark reference labels committed.

## Next

Qualify the eight source groups one at a time using original publication and legally accessible replication documentation. Start with row 7, DOI [10.1111/ajps.12504](https://doi.org/10.1111/ajps.12504), then row 14/15 group; read research design and provenance, confirm rights separately, reconstruct a typed target from source context before opening corresponding benchmark reference, evaluate exact identity not numeric coincidence. Quarantine unresolved semantics and rights; do not use reserved references. If this source cannot support a defensible independent qualification, prefer a smaller public independently verified mechanism/task with explicit license instead of scoring a convenient unverified label. No new data source or model adoption.
