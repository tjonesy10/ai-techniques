# X123: versioned public text registry, precise invalidation and historical memory

Test actual seven historical SPDX license-list metadata releases, not invented changes. [SPDX data access documentation](https://github.com/spdx/license-list-data/blob/main/accessingLicenses.md) describes the JSON summary list and release tags; [SPDX list](https://spdx.org/licenses/) explains standardized identifiers and deprecation. This is a **metadata retrieval and derived state benchmark only**, not legal interpretation, license compliance or an opinion on any license. Raw data stays local; no redistribution license assumed. Each source is pinned by resolved commit and SHA-256:

| Version/tag | Commit | SHA-256 of json/licenses.json |
|---|---|---|
| v3.20 | b1540c68110ea1ba11261f9f2c29d04958c6fe54 | 98ae79cfe6e163b323a63d8ab0ed5caca1862fe5f717a301150274ccb971d35d |
| v3.21 | 888d924cbfefbafbd0cb9dbb6184d52aa21e91c2 | edcce357861559fe8c63877e55dbf4b070565e410812cac83b5ded53a628c68e |
| v3.22 | 2dc9a03a1b8df042c683924bbd6b703ade448a0d | b4a436c1b6e713e571fc6cddf42986e95f6c4f37d59d2eb6207e6e7013e8eeff |
| v3.23 | 8c0ba506bd1be224c2a5454b7b12cfe080068e5c | 2eb4b4253ada6af3f24c72e9d716ff0ab5ddb8f8a58c3cb3e2708b69a50f144b |
| v3.24.0 | ddf4c0fe8ec024714fb97812abc378eb9a4d83be | 2455d63fb9bcc1eef49bad9fe5bd78e3dd3c2e71c31999f403fe738cdc67cae2 |
| v3.25.0 | d685a936bed3dbdd9b668c51f5e0f467ed5d1bd5 | 22cfe1da6dc1c2751373651f8d2ebfdd97ea5e1039730733cdfb9d168734a898 |
| v3.26.0 | 8a04f0303d95c4f932210b118588c662665bd383 | 1a220bf78a5e9de811e1f45efba0bdf0f72454ac05ef84c035e2dbb540496d80 |

Files are fetched from raw.githubusercontent.com/spdx/license-list-data/COMMIT/json/licenses.json. No outcomes inspected before this registration; initial schema keys inspected only. Use all distinct IDs across all seven releases (retrospective fixed test query inventory, not a claim of online foresight). Each ID has five questions: listed, name, isDeprecatedLicenseId, isOsiApproved, isFsfLibre. Absent ID, absent field, and field value (including false) distinct. Names are exact English source strings, not generated interpretations. Also ten set-valued questions: case-insensitive substring in name for fixed terms GNU, Apache, BSD, Microsoft, Open, public, license; and three flags explicitly true. Results sorted IDs. No guess for missing data.

## Online cache and historical archive

Compare four arms on every snapshot: stale-first cache never refreshed; full recompute all queries per release; row-version cache updates ID questions only on projected row changes, recomputes all set queries on any row change; field/predicate-aware cache updates ID questions only if that field/existence changes, and adjusts set membership by checking changed rows (specific predicate field/existence changed only). All arms use same pre-parsed metadata; count per-ID answer evaluations, aggregate predicate tests, row/field change comparisons separately; combined counts are logical work units not equated latency. Include parsing/setup and per-arm elapsed separately; no assumption that fewer evaluations are faster. For incremental arms, cache must retain exact dependency scope and correct absence transitions. Preserve rows with actual source string values.

Serialize full projected history and a delta archive: first snapshot represented as add events, later per-ID add/delete/changed-field events only. Field absence explicitly distinct from false. Independently replay every release and answer all historical questions, compare latest-only answers and full snapshots; report deterministic compact JSON bytes and gzip bytes (mtime=0, including initial state and version labels). This models exact projection only; original raw docs still needed for full provenance and unrelated questions, so do not call this total storage saving.

Primary gates: field/predicate results exactly equal full independent SQL evaluation across all releases; historical delta replay exact regardless of value changes; >=50% reduction in evaluated ID answers + aggregate row predicates relative to full recompute (exclude but report change-detection overhead); raw projected delta archive strictly smaller than full projected snapshot history; report timing and compressed size regardless of result. Retain stale baseline errors and cases where source changes do not affect queries.

Independent audit: SQLite JSON functions independently extract records/fields from pinned raw bytes; independently derive SQL query answers, verify each candidate receipt and logical cost counters with separate reference calculation; reconstruct delta archive from events and validate exact fields through each release. Corrupted answer, missing field distinction, missing delta, wrong history version, stale aggregate, cost corruption must be detected. Repeat deterministic receipts exactly. Candidate/audit/repeat <=120s <=1 GiB RSS. No model, paid service, physical measurements, or legal recommendations.
