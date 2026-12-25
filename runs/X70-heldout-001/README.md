# X70 — bounded ARC program induction: negative result

The frozen grammar did not cover this public evaluation slice. There was no demonstration-consistent program with a supported prediction for any task. The independent tuple implementation reached the same result as the NumPy implementation. This is a failed architecture candidate, not a failed benchmark execution.

| Policy | Correct tasks | Wrong | Abstained | Programs attempted | Primitive calls |
|---|---:|---:|---:|---:|---:|
| Copy | 0 | 120 | 0 | 0 | 0 |
| First shallow | 0 | 0 | 120 | 2,160 | 2,168 |
| Shallow first, depth two | 0 | 0 | 120 | 36,840 | 62,006 |
| Exhaustive consensus | 0 | 0 | 120 | 36,840 | 62,006 |

All 126 test-grid labels compared exactly where a prediction existed, zero correct grids. The depth-two search expands the attempts 17.1× without producing any supported hypothesis. No agreement/ambiguity conclusion is possible because there are no candidates. Abstaining avoids a wrong submission but is not a solved task.

## Reproduction

Protocol: [X70](../../docs/arc-program-induction-proving-ground.md), registered at `6595dcc3cc663c320a549c4fc4b4cd5b2660cf57`. Frozen candidate and independent checker: `f584efd43776f3ff27ddf131311c8aa323716880`. Python 3.12.16, NumPy 2.3.5, CPU. The cloud outage at 13:11 UTC was resolved at the next wake; no DSL changes were made.

From the repository root:

```sh
PYTHONPATH=. python3 -m unittest discover -s benchmarks/arc_programs -p 'test*.py'
PYTHONPATH=. python3 benchmarks/arc_programs/prepare.py /tmp/x70-data
PYTHONPATH=. python3 benchmarks/arc_programs/evaluate.py /tmp/x70-data/inputs.json > /tmp/x70-output.json
PYTHONPATH=. python3 benchmarks/arc_programs/verify.py /tmp/x70-output.json /tmp/x70-data/inputs.json /tmp/x70-data/labels.json
python3 runs/X70-heldout-001/restore.py /tmp/x70-data/inputs.json > /tmp/x70-restored.json
PYTHONPATH=. python3 benchmarks/arc_programs/verify.py /tmp/x70-restored.json /tmp/x70-data/inputs.json /tmp/x70-data/labels.json
```

Three unit tests passed, six deliberate receipt corruptions rejected, independent audit matched all 36,840 enumerated trials and all decision receipts. All 120 task names, sizes, and Git blob hashes independently matched the pre-registered manifest; the source SHA-256 hashes are published in sources.json. The archive is compact JSON receipts with copy-policy input grids omitted and reconstructed on restore; no source task grids are redistributed. Raw labels were separate from the evaluator's input file; the candidate invocation received only the input path. Timing: actual aggregate solver inner time 0.314s; separate process candidate 0.441s; separate audit 2.381s (inner 2.322s); peak children RSS 24,988 KiB. Single run, shared local CPU and timing noise; no measured watts, energy, or cost per accepted task because successes are zero.

## What to do next

The main bottleneck is representation, not enumerating more combinations of these operations. Develop a separate object-aware grammar on ARC training tasks (connected components, object properties and relations, local transformations and composition). Test whether it can fit task demonstrations at all before expanding depth; use a separate diagnostic for hypotheses that fit demonstrations but disagree on test grids. Preserve the X70 negative result; freeze any subsequent program family before touching a disjoint public evaluation slice. Public tasks are not a secret score. None of these results refutes other symbolic representations or establishes general intelligence.
