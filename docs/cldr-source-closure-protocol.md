# X561: source-closed versioned currency metadata reports

W0/W3 integration, not financial/legal advice, model inference, or a
claim about today's tender. Input authority is explicit typed release,
region and date; no interpretation of free text. Unicode CLDR JSON
distribution: [format and packages](https://github.com/unicode-org/cldr-json/blob/main/PACKAGES.md),
[LDML supplemental data](https://unicode.org/reports/tr35/tr35-info.html).
Development format inspection only on release 42. Freeze held-out
commits from git tag metadata before reading their contents:

| CLDR | Git commit |
|---|---|
| 43 | c3349f36f4d4808a0c5e52b63fff16de8b867edf |
| 44 | 568e0345366ae2e67adab2f9328050df9a2c291a |
| 45 | 42d06bf369c1250447968ab070ba1c9d7ddf4282 |
| 46 | af578fc51f811ad8dab7d027f48a5a88c91dcb46 |
| 47 | 16f6b8578ba5fe98959034706f337674f816fc3f |

Each commit supplies cldr-json/cldr-core/supplemental/currencyData.json
and cldr-json/cldr-numbers-full/main/en/currencies.json. Obtain inert
bytes only from commit-specific URLs, record SHA256 and size. No code
execution, no raw source redistribution. Strictly require declared
CLDR release and English identity, hash equality to acquired manifest,
both source roles and expected revision. Manifest authority is a
trusted local acquisition fixture, not third-party signatures.

For every region present in each release, use four fixed date strings:
2023-01-01, 2024-04-05, 2025-03-31, 2025-12-31. Define active under
this benchmark as _from <= date <= _to (missing bound unbounded),
excluding _tender == "false"; report unique sorted currency codes and
their exact English displayName. Empty lists permitted, missing any
name holds that query. Dates describe source assertions, not current
exchange rates, tender or advice. Require valid ISO-date bounds when
present (start/end inclusive is an explicit fixture convention).
No fitting, selection or sampling based on outcomes.

Arms: direct parse-once exact join with no durable publication versus
typed frozen manifest acquisition plus same join and atomic SQLite
batch publication and readback. Compare computation plus hash/parse,
serialization, database commit and readback per accepted report;
separate external fetch and audit. Two release orders with fresh DBs.
Keep per-row output digests and source revision/hash bindings, not raw
labels. Independent auditor uses SQLite temporal join over raw source
rows, not candidate filtering. All cross-release source substitutions
(20 ordered pairs, both source roles), tampered manifests, missing
sources, and per-row wrong output-digest mutations must hold or be
rejected by auditor. On each release actual child process exit just
before and just after commit; recover in fresh process and require
exactly one batch per release, no partial batch or duplicate. Immutable
batch: different content for an existing release is rejected.

Six integrity gates: (1) all region/date identities exactly once/arm;
(2) exact query disposition and output hash independently agree;
(3) receipts bind both correct source revisions and hashes even when
output unchanged; (4) all wrong-output mutations rejected; (5) all
cross-release, missing and tampered acquisitions rejected; (6) durable
before/after replay exact and no partial/duplicate batches. Report
actual changes between consecutive releases separately from source-only
revision changes. No economic adoption if worker CPU per accepted row
> direct in either order; durability is additional capability, not a
claim of speed. Cap each run 120s. No energy measurement.
