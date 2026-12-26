# X123: historical memory and predicate-aware cache on real changing documents

**All registered gates passed.** Across seven pinned SPDX license-list historical releases, the field/predicate-aware cache gave 23,870/23,870 exact current answers and the field-delta archive reconstructed 23,870/23,870 exact historical answers. Compared with full recompute, it performed 83.71% fewer answer/predicate evaluations; delta projection used 16.82% of raw full-projection bytes. This is an exact metadata workload, **not legal interpretation, license advice or free-form semantic understanding**.

[Protocol and source pins](../../docs/versioned-text-registry-protocol.md), [registration](preregistration.json), [machine-readable summary](summary.json). The corpus grew from 536 to 680 IDs over seven released source documents (144 additions, five patches in projected fields, no removals). Source documentation [SPDX versioned access](https://github.com/spdx/license-list-data/blob/main/accessingLicenses.md). We keep raw source files local and pin every exact SHA. Questions use a retrospective union of 680 identifiers, five questions per ID and ten fixed set predicates. This is not a forecast of what users will ask.

## Current query results and work

| Policy | Exact / 23,870 | ID evaluations | Aggregate row predicates | Row comparisons | Field comparisons | Arm time (s) |
|---|---:|---:|---:|---:|---:|---:|
| Stale first cache | 20,918 | 3,400 | 5,360 | 0 | 0 | 0.00380 |
| Full rebuild | 23,870 | 23,800 | 43,330 | 0 | 0 | 0.02232 |
| Row-version cache | 23,870 | 4,145 | 43,330 | 4,080 | 0 | 0.01211 |
| Field/predicate cache | 23,870 | 4,125 | 6,811 | 4,080 | 745 | 0.00787 |

A cached initial state returned 731 wrong answers on the final release alone; across all releases it returned 2,952 wrong. The field/predicate policy distinguishes absent IDs, unreported fields and boolean false. When rows change, it updates only affected answer fields and set membership instead of re-evaluating every row. With detection counted as additional logical operations, 15,761 versus 67,130 (76.5% fewer; these units are not equivalent CPU work). Timings are tiny in-process single-run observations, not claims about production latency; full input parsing is shared and measured separately.

## Historical exact memory

| Projection archive | Compact JSON bytes | gzip bytes |
|---|---:|---:|
| Full snapshots | 496,246 | 58,960 |
| Initial state plus exact field deltas | 83,444 | 10,213 |

The delta archive represents 83.18% fewer raw bytes and 82.68% fewer compressed bytes than full projected histories. Replaying the latest state for historical questions made 2,184 errors; replaying exact deltas was perfect for these questions. This is a narrowly projected archive (ID, names, selected flags). It does not replace the original source documents and is not a total system storage or neural compression claim. The release series is largely additive; high churn, deletions and complex text semantic changes require separate tests.

## Reproduction

Use exact commits and hashes in the protocol to obtain each `json/licenses.json` as `ASSETS/VERSION.json`; the version filename includes the `v` prefix.

```sh
python tools/versioned_text_registry.py ASSETS /tmp/x123-original
python tools/versioned_text_registry_audit.py ASSETS /tmp/x123-original
python tools/versioned_text_registry.py ASSETS /tmp/x123-repeat
cmp /tmp/x123-original/receipt.json /tmp/x123-repeat/receipt.json
```

Candidate 0.186s, peak 28,892 KiB; source parse 0.027s, archive/replay/size 0.062s. Audit 1.368s, peak 75,052 KiB; repeat 0.130s. Independent SQLite JSON extraction and SQL queries audited 95,480 online arm decisions plus 23,870 historical answers, each logical cost counter and every delta. Six corrupted controls rejected; exact deterministic receipt SHA-256 `b6e0235e8667c45a2e59478846e4b4db4065b0dc50c171b8cad656c7695f343a` repeated. Regenerate rather than redistribute full receipt. No model/API, real human review, USD estimates or watts.

**Implication:** Dependable long-running AI does not need to relearn all prior facts or re-run every prior question whenever a source changes. Retain explicit dependencies, exact history and version-bound updates; only optimize neural representations after measuring whether they add accepted useful work.
