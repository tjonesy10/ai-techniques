# X72 — local and relational edits (development)

The new 62-rule bank improves the prior portfolio, but the benefit is uneven across two 120-task slices of the training set. A unanimous wrong answer demonstrates that agreement among hypotheses is not truth.

| Policy | First 120 correct/wrong/abstain | Next 120 correct/wrong/abstain |
|---|---:|---:|
| Copy | 0 / 120 / 0 | 0 / 120 / 0 |
| Prior first / consensus | 5 / 0 / 115 | 7 / 0 / 113 |
| Edit first / consensus | 9 / 0 / 111 | 1 / 1 / 118 |
| Both cascade orders / union consensus | 13 / 0 / 107 | 8 / 1 / 111 |

Combined: 21/240 correct compared with 12/240 prior; 1 wrong accepted, 218 abstained. The second slice exposes a generalization failure within the new edit bank: task 60b61512 has two exact demo-consistent bbox-fill marker hypotheses (different background rules), both predict the same incorrect test outputs. No competing predictions disagree, so consensus cannot detect this error. This is a development observation; the next public evaluation slice must be frozen separately. No architecture claim beyond this narrow bank.

Exhaustive counts in first/second slice: 64,933/64,679 grid operations; 27,134/26,499 object operations; 1,106/1,057 object parser cache builds; 7,840/7,701 edit applications. The two cascade orders give equal quality but different per-bank prefix costs: e.g. on first slice edit-first reduces grid from 63,048 to 58,445 and object calls from 25,242 to 23,514 while raising edit calls 6,909→7,162. These counts are not interchangeable and timings are not measured in isolation. Candidate process 2.675/2.123s; independent audit process 3.477/2.921s, cumulative child peak RSS 29,840 KiB. No power/currency measured.

## Reproduce and audit

[Protocol](../../docs/arc-local-edit-proving-ground.md) registered at `1eb7c675de35c370580fb1bf408729a90f42747b`; frozen source `13c029f231785b12f021b106a8679304084984f5`. Pinned ARC-AGI training directory, lexical offsets 0 and 120, 248 test grids, disjoint names and individual content hashes in sources-*.json. Python 3.12.16, NumPy 2.3.5. Run [the harness](../../benchmarks/arc_edits/README.md) on CPU. Independent tuple grid, union-find object and target-centric edit implementations matched all 140,400 candidate trials and policy/cost receipts, including separate scoring against source labels. Seven unit tests passed, including 3,720 differential synthetic grids/program pairs; twelve deliberate corruptions rejected (six each slice).

Archived receipts omit raw copy grids, reconstructed from pinned inputs; generated predictions retained. After preparation:

```sh
for i in 0 120; do
  python3 runs/X72-dev-001/restore.py $i /tmp/x72-data-$i/inputs.json > /tmp/x72-restored-$i.json
  PYTHONPATH=. python3 benchmarks/arc_edits/verify.py /tmp/x72-restored-$i.json /tmp/x72-data-$i/inputs.json /tmp/x72-data-$i/labels.json
done
```

## Next step

Run the unchanged three-bank portfolio on a fixed disjoint public evaluation slice (lexical offsets 120–239, not X70's first 120), registering that plan before source download. Alternatively test a task-local neighborhood lookup/rule learner on training only and freeze independently. A richer grammar should be judged by incremental exact tasks, wrong acceptance, and cost, not its count of candidate programs. Development coverage remains far from general reasoning.
