# X482: shape-diversity queries and unknown family holds

**4/6 gates; no adoption.** Novel shape probes identify visible branch changes but systematically miss same-shape conditions; the more complete shape coverage actually increases wrong releases. This is a synthetic counterfactual study, not external benchmark evidence.

[Protocol](../../docs/wsp-shape-coverage-protocol.md). 27 tasks, 540 untouched rows, 3 demonstrations and 8 available queries per task. All equal-budget arms take exactly 54 labels; full takes 216. Three modes use matched inputs within each of nine sibling groups. Fixed X479 bounded candidate synthesis; no model inference, learned weights or neural execution. No source corpus distributed.

## Results

Each cell is correct / wrong / held, all 540 rows unless stated. Same deterministic interpreter; scoring only, no user-facing effects.

| Policy | Top | Consensus | Guarded consensus | Contradicted tasks | Candidate ceiling |
|---|---:|---:|---:|---:|---:|
| initial | 396/144/0 | 278/100/162 | 128/25/387 | 0/27 | 396/540 |
| active | 268/72/200 | 262/69/209 | 160/12/368 | 10/27 | 268/540 |
| hash | 284/56/200 | 262/46/232 | 183/19/338 | 10/27 | 284/540 |
| short | 260/60/220 | 223/52/265 | 132/12/396 | 11/27 | 260/540 |
| shape | 324/36/180 | 291/31/218 | 291/31/218 | 9/27 | 324/540 |
| hybrid | 324/36/180 | 311/35/194 | 311/35/194 | 9/27 | 324/540 |
| full | 180/0/360 | 175/0/365 | 175/0/365 | 18/27 | 180/540 |

Guarded release by mode (180 rows each):

| Policy | Plain | Visible branch | Hidden branch |
|---|---:|---:|---:|
| initial | 51/0/129 | 51/0/129 | 26/25/129 |
| active | 92/0/88 | 40/0/140 | 28/12/140 |
| hash | 111/0/69 | 21/0/159 | 51/19/110 |
| short | 80/0/100 | 24/0/156 | 28/12/140 |
| shape | 161/0/19 | 0/0/180 | 130/31/19 |
| hybrid | 173/0/7 | 0/0/180 | 138/35/7 |
| full | 175/0/5 | 0/0/180 | 0/0/180 |

Hybrid and shape-only selected both novel run-shapes in every task, leaving no opportunity to probe the B tag (same character shape as A). All nine visible conditional tasks contradicted the initial family and held all 180 rows. All nine hidden tasks escaped contradiction and hybrid released 138 correct and 35 wrong; shape-only 130 correct and 31 wrong. Active alone detected six hidden tasks, retaining 28 correct and 12 wrong gated outputs there; its visible arm retained 40 correct and zero wrong with the shape gate despite five undetected conditional tasks. Full labels contradicted all 18 branch tasks, and correctly released 175/180 plain rows, holding all 360 branch rows. Failure to find a program is bounded search evidence, not proof that no expression in the full DSL exists.

Hybrid guarded precision 311/346 = 89.88%, coverage 346/540 = 64.07%; active 160/172 = 93.02%, coverage 172/540 = 31.85%. Hybrid released 151 more correct rows but 23 more wrong ones. Shape novelty is a useful query feature, not evidence of semantic coverage. Do not promote candidates merely because they agree within a fixed family.

## Gates

- sample: PASS
- hybrid_vs_active: FAIL
- visible_and_plain: PASS
- overall_precision_coverage: FAIL
- independent_replay: PASS
- cost: PASS

## Reproducibility

Freeze: 98a855cff5a0c149247f7449ccb1297d61b036d1.

From repository root:

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python3 tools/x482_shape.py /tmp/x482-primary.json > /tmp/x482-primary-score.json)
(ulimit -t 240; python3 tools/x482_shape.py /tmp/x482-repeat.json > /tmp/x482-repeat-score.json)
(ulimit -t 240; python3 tools/audit_x482_shape.py /tmp/x482-primary.json > /tmp/x482-audit-score.json)
cmp /tmp/x482-primary.json /tmp/x482-repeat.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

Primary 46.910 CPU s / 19,968 KiB peak RSS; repeat 44.835 s / 19,712 KiB; independent audit 5.081 s / 27,940 KiB. Exact canonical receipt digest 3138363b9018cfc6c206e3438923eda868fcac531f9b44af868a37e4c5daf406. Independent audit checked all 486 selected labels, all 3,780 row-policy decisions (11,340 predictions), candidate fit, separate reference logic and query choice, and rejected 108 modified receipts. Full repeat byte-identical. Shared input generator; does not independently prove search completeness. 51 WSP regression tests passed. No power estimates. Raw generated receipts can be recreated but are not committed.

## Next experiment

Freeze a fresh orthogonal family probe that values literal-field categories and support for alternative conditional explanations in addition to shape and output disagreement. Compare explicit branch-capable synthesis against flat hold, with hidden condition unrelated to obvious flag names, multiple correlated features and unchanged controls; ask whether two queries have sufficient information at all. In practice, use revision-bound skills only after both operator adequacy and independent semantics tests. Avoid more weight-compilation tests until proposal quality improves.
