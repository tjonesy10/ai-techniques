# X516: actual maintenance test prioritization, not a proxy

**Four of five gates passed; do not adopt the impact report as a default test prioritizer.** The experiment asks whether X514/X515's correct structural evidence helps a fresh maintainer find actual regressions sooner. [Protocol](../../docs/full-suite-test-priority-protocol.md), [code](../../tools/x516_test_priority.py), [raw outcomes](result.json).

Pinned clean lab revision, green baseline: 554 tests, one skipped. Six frozen synthetic fault edits in a disposable worktree, not historical user bugs. Two full-suite orderings per edit, 6,648 individual test starts plus 554 clean baseline starts. Same membership, same failures/errors and skips across all pairs. All six faults detected, including the non-code correction-record corruption. All original bytes restored and worktree removed. Independent forward reachability matched reverse traversal. No executed tests excluded.

| Edit | Fail/error count | First failing test rank: search / graph | First failure wall including prep: search / graph (s) |
|---|---:|---:|---:|
| Retraction | 4 | 1 / 1 | 1.330 / 1.670 |
| Proof depth | 2 | 1 / 1 | 1.023 / 1.798 |
| Horn conjunction | 4 | 1 / 1 | 1.011 / 1.613 |
| Memory evidence | 4 | 129 / 10 | 1.771 / 1.594 |
| Plan regression | 2 | 1 / 1 | 1.065 / 1.755 |
| Correction record (data-only) | 3 | 3 / 3 | 1.359 / 1.934 |

Graph improved first-failure rank only for the shared memory helper, and improved end-to-end time in 1/6 edits. Sum first failure time 7.559 s baseline vs 10.364 s graph (+37.1%) including amortized cold index cost. Cold graph construction 2.876 s for 1,319 modules; if already paid for elsewhere, warm-only sum 7.488 s, just 0.93% faster than baseline in this cohort (not the registered primary metric). Charging the whole cold build to the first edit would yield 4.066 s rather than 1.670 s for that edit. Total full-suite wall incl preparation 53.862 vs 58.041 s (+7.76%). Graph found zero impacted modules for data-only control; path/symbol search still found the failing test. On three edits, rank orders identical; on two others, both already found fault at first test. The index helps a specific indirect dependency, not the usual named-test case.

Timing includes actual subprocess startup, discovery, assertions, baseline text search, incremental graph build, independent graph traversal and amortized full cold build; suite allocation results measured in two alternating arm orders. Dependency installation and initial worktree setup excluded equally, no external test execution or paid compute. CPU and per-edit raw ranks/failures/receipts retained in result.json. Testmon not run because this is a unittest suite without matched pytest/Testmon setup. No model calls or cold-agent fix trial; a cheap falsification before model spend. Tiny synthetic development cohort, not population estimate.

## Decision

Keep ordinary diff/path/symbol search as default. Use static impact map as optional evidence when named/direct tests are absent, especially shared helpers, if it already exists or can be cheaply built. Do not skip tests. Correct structural evidence does not imply less maintenance effort. Do not proceed to an expensive full agent handoff experiment on these data. Next useful experiment: targeted, independently selected real cross-module changes, or test the cheaper Git-object identity cache ablation; either compare against actual end-to-end work rather than merely parse counts.

Reproduce with the pinned revision in Git history and pinned local dependencies installed:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x516_test_priority . /tmp/x516-result.json
```

Publication verification: 4,456 ledger records, preregistrations, 61 pinned datasets, internal links, generated findings/frontier/site and diff checks valid; full clean regression 554 tests, 553 passed and one skipped.
