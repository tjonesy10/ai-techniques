# X433 — position-aware tool references and incremental result feedback

**Completed Dec 28, four of six gates; no adoption.** [Frozen protocol](../../docs/nestful-incremental-experiment.md), remote freeze `0a09eaeb84af744c22fc1ce46e535cfecd235926`. Eight fresh, source-only hash-selected NESTful math rows; all 12 X432 IDs excluded. Reference plans independently executed and numeric answers match 8/8; all have dependencies, two exceed the registered six-call cap and remain in denominator. Same Dory2 Q4 checkpoint, one loop, same tools/questions in all arms, 96 output tokens per case cumulatively, up to six operations. Order alternated, shared load. Public development cohort, not full benchmark.

| Actual model comparison | Whole raw | Position grammar | Incremental feedback |
|---|---:|---:|---:|
| Cases / complete | 8/8 | 8/8 | 8/8 |
| Model forwards | 8 | 8 | 48 |
| Executable | 5 | 8 | 8 |
| Forward/self references | 3 | 0 | 0 |
| Executable with dependency | 2 | 5 | 1 |
| Terminal numeric match | 1 | 1 | 0 |
| Canonical exact | 0 | 0 | 0 |
| Strict accepted | 0 | 0 | 0 |
| Input tokens | 2,064 | 2,064 | 14,804 |
| Output tokens | 471 | 481 | 662 |
| Model CPU seconds | 437.696 | 473.229 | 1,491.096 |
| Runner CPU, seconds | .0031 | .0050 | .0233 |

Actual 64 forwards. The position grammar removes all three raw cases with impossible references and increases executable plans 5→8 at 8.1% model CPU overhead. It does not increase the numeric match count, nor is a numeric match by itself a valid dependent plan: the same single raw/position case has noncanonical, nondependent outputs. Incremental feedback runs six steps on **every** case, no explicit STOP, gives no correct final result and uses 3.15x model CPU vs position grammar, 7.17x input tokens and 1.38x output tokens; all cumulative output caps verified. Intermediate numeric values are computed, not oracle semantic feedback. Position-based grammar is useful for syntax and executable references only, not an accepted reasoning improvement. Model competence and stop selection remain bottlenecks. No per-accepted CPU ratio (zero denominators).

Replay reconstructs all 64 prompt and grammar digests, validates per-call/case cap and receipt reconciliation, re-executes each feedback prefix and compares to the recorded steps; audit repeat identical apart from audit CPU time. Uses same bounded numeric evaluator and fixed publisher gold as [X432](../X432-dev-001/README.md); original arbitrary upstream functions not executed. No independent outside grader of alternative prose solutions, no hidden holdout, no broader agent performance result.

Gates: source integrity (pass), position references (pass), feedback references (pass), feedback +2 strict improvement (fail), no regression relative to position (pass but vacuous, baseline zero), CPU per strict accepted (fail). Both zero correctness gates fail despite structural improvement. Shared compile, source selection, model load and all forwards wall 418.345s, child CPU 2,405.629s, peak child RSS 3,413,440 KiB, source selection CPU .428s, load CPU/wall 1.916/1.916s, audit CPU .225s initially; restore/setup outside timing. No paid compute or power measured.

Next: don't keep optimizing the same weak Dory arithmetic planner with more loops or repeated tool feedback. Test competence first on a new disjoint source, compare direct numeric answers and a cheap exact domain solver when available; evaluate typed composition on a task with genuine feasible proposals. Keep position-aware reference constraints as a structural guard, not a claim of semantic accuracy. Preserve failures.

## Reproduce

Fetch the pinned NESTful JSONL and restore pinned Dory/runtime as in [X432](../X432-dev-001/README.md), then:

```sh
python3 -m tools.x433_incremental_probe /tmp/nestful.jsonl /tmp/models /tmp/x433
python3 -m tools.x433_incremental_audit /tmp/nestful.jsonl /tmp/x433
python3 -m unittest discover -s tests -p test_x433_incremental.py
```

Verification: two targeted tests, 392 full-suite tests, 3,672 validated records, 52 dataset resources; preregistration and links pass; regenerated findings/frontier/site check and diff whitespace check pass.
