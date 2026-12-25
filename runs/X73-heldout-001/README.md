# X73 external public evaluation results

Protocol registered at `f32f1ae187240aacec7e05435e15b7dc4436068f`; candidate and independent verifier frozen at `11237a2a7aa1d37cdf4e58e770610de6f67b0488`. Data revision 399030444e0ab0cc8b4e199870fb20b863846f34. The manifest preselects evaluation rows 120–239, disjoint from X70's first 120. All 120 Git blob hashes verified. 125 test grids; primary metric is all-test-grids exact per task.

| Policy | Exact | Wrong accepted | Abstain |
|---|---:|---:|---:|
| Copy | 0 | 120 | 0 |
| Prior geometry/object, first or consensus | 1 | 0 | 119 |
| Edits, first or consensus | 0 | 0 | 120 |
| Either fallback order | 1 | 0 | 119 |
| Full union consensus | 1 | 0 | 119 |

The sole support was one geometry program on 60c09cac. No edit or object candidate fit all demonstrations and gave valid predictions. X72 development gains failed to transfer to this sample; zero observed false admissions is not evidence of calibration with one admission. Do not continue expanding this fixed bank based on public evaluation labels. New task-local learning or rule representation would need training-only design before another frozen evaluation.

Exhaustive candidate process 2.675 s, audit 3.878 s; cumulative peak child RSS 27,860 KiB. All 70,200 trial positions checked independently; 6 corrupted receipts refused and 7 regression tests passed. Union required 63,419 grid, 26,040 object, 7,504 edit calls and 988 parser builds; operation counts not comparable units. No per-policy timing (logical prefix costs) or power measurement. Public evaluation, not private leaderboard; no guarantee of prior exposure exclusion.

## Reproduce

From repo root (Python 3.12, CPU, with pinned public archive access):

```sh
python3 -m unittest benchmarks.arc_edits.test_edits -v
python3 benchmarks/arc_portfolio_eval/prepare.py /tmp/x73-data
PYTHONPATH=. python3 benchmarks/arc_edits/evaluate.py /tmp/x73-data/inputs.json > /tmp/x73-output.json
PYTHONPATH=. python3 benchmarks/arc_edits/verify.py /tmp/x73-output.json /tmp/x73-data/inputs.json /tmp/x73-data/labels.json
python3 runs/X73-heldout-001/restore.py /tmp/x73-data/inputs.json > /tmp/x73-restored.json
PYTHONPATH=. python3 benchmarks/arc_edits/verify.py /tmp/x73-restored.json /tmp/x73-data/inputs.json /tmp/x73-data/labels.json
```

Metrics, pinned task hashes, compressed candidate receipts and restore command are included; raw test inputs and outputs remain in original dataset. Restored receipts matched original output and independent audit except elapsed audit time, which naturally varies. Candidate times in receipt are observations, not expected reproducible constants. No source data copied in full; no paid inference.

Next: register a small benign reasoning-data quality and compute tradeoff experiment using [OpenFrontier-10K](../../docs/resources.md) for training or development, not as external evaluation; use a separately sourced frozen benchmark.
