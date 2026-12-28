# X427: external SParC analytics contract-memory diagnostic

The candidate generator is the bottleneck. Both model arms used the same three candidate SQL statements and NONE per question; the correct SQL is among them for only **2/24** cases. Both exact and diagnostic execution candidate coverage were 2/24. All 24/24 gold queries executed. Lexical top candidate gets 2/24; always NONE gets 22/24 (a rejection benchmark, not useful work). Do not use aggregate accuracy dominated by rejection to claim report completion.

| Backend / arm | Exact choice | Useful exact SQL | Correct NONE | Wrong SQL | Wrong NONE | Execution match | Prompt tokens | CPU seconds | CPU s / useful exact |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 full | 6/24 | 2 | 4 | 18 | 0 | 2 | 3052 | 242.88 | 121.44 |
| dory1 contract | 6/24 | 2 | 4 | 18 | 0 | 2 | 2320 | 191.23 | 95.61 |
| inkling3 full | 8/24 | 1 | 7 | 16 | 0 | 2 | 3088 | 909.36 | 909.36 |
| inkling3 contract | 11/24 | 1 | 10 | 13 | 0 | 2 | 2339 | 745.15 | 745.15 |

## Gates and actual whole-process cost

- dory1: 0 gains, 0 useful regressions. Gates: all_outputs=True, candidate_coverage=False, useful_gain=False, no_regression=True, wrong_sql_nonincrease=True, lower_cpu_per_useful=True. Whole model process: 437.32 CPU s; 76.08 wall s; peak 3.09 GiB. Raw invalids full/contract 0/0. Audit 0.0344 CPU s.
- inkling3: 0 gains, 0 useful regressions. Gates: all_outputs=True, candidate_coverage=False, useful_gain=False, no_regression=True, wrong_sql_nonincrease=True, lower_cpu_per_useful=True. Whole model process: 1657.22 CPU s; 289.78 wall s; peak 7.20 GiB. Raw invalids full/contract 15/17. Audit 0.0253 CPU s.

Source selection: 67 eligible, 354 skipped (plus excluded inspected row 0), 17 eligible DBs, generation 0.1008 CPU s. 96 actual one-token forwards combined. Model load/setup receipts distinguish one-time previous downloads from these processes. No power measurement.

## Interpretation and next step

The external transfer gate fails: the candidate budget cannot express the needed plan. A full conversation or a compact previous SQL contract cannot rescue a gold choice outside the option set. This diagnostic uses publisher-provided prior SQL in both arms (teacher forcing), a 24-case development cohort, and does not establish autonomous conversational SQL or authority. The scores compare exact normalized SQL and independent read-only SQLite row multiset equality; the latter is diagnostic only and ignores ordering. No SQL was executed outside disposable public read-only databases; no actions or reports were published.

Next: freeze a new candidate generator study (not post-hoc repair here). Test typed edit operators for joins, WHERE, GROUP BY, ordering, and changes in referents, plus independent candidate recall and execution fidelity before using the neural chooser; evaluate on newly selected dialogues not this development subset. Keep a NONE/clarification route.

## Reproduction and scope

[Protocol](../../docs/persistent-worker-sparc.md), [preregistration](preregistration.json). Frozen protocol commit `de69ffda6796d72fed98d6dbbc9879eebcdf28b6`; preparation failed on a schema tuple index before measurements. Repaired accessor only, published `1d8390d05ecb4b1e61f8518525b7239428829839`; see [preparation failure](preparation-failure.log). No metric, sampling or candidate rule was changed after observing results. Source and model revisions in protocol and setup. Prompt/SQL hashes and generated one-token choices archived rather than republishing raw SParC text or Spider database content.

Run `python -m tools.x427_sparc_proposals` with the source and output paths (see CLI), then call `tools.x272_openbook_probe.run(workspace, out, backend)` and `python -m tools.x427_sparc_audit /tmp/x427 /tmp/x427/run BACKEND`. The scorer separately loads publisher labels and executes read-only source/candidates. It is an independent outcome checker rather than independent reproduction by another team. See metrics and row receipts for all outputs.

Validation before publication: 3,655 records; preregistration and internal links valid; 377 tests (376 passed, one skipped); git diff --check clean.
