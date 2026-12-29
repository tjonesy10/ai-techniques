# X479: demonstration-to-typed text program transfer

[Preregistered protocol](../../docs/wsp-pbe-protocol.md), frozen before held-out execution. Source [Microsoft PROSE benchmarks](https://github.com/microsoft/prose-benchmarks/tree/8e3349ae8575c2615926b76170b287b6dddb5a73), selected synthetic Transformation.Text cases under CC BY-SA 4.0, copyright Microsoft 2018. The protocol's prospective count of 22 test directories is an arithmetic typo: the unchanged metadata rule enumerates 23 (10+3+1+1+1+7); 4 excluded by fixed size bounds, 19 scored. No change to membership, code, thresholds or split after freeze.

| Arm | Correct rows | Wrong | Held | Whole tasks exact |
|---|---:|---:|---:|---:|
| First demo constant | 14 | 510 | 0 | 1/19 |
| Single fitting atom | 516 | 0 | 8 | 14/19 |
| Composed | 519 | 1 | 4 | 16/19 |
| Agreement | 517 | 1 | 6 | 15/19 |

Three demonstrations per task, 524 held-out rows in all. Composed 99.05% row accuracy and 84.21% whole-task success. Agreement precision 517/518 (99.81%), coverage 518/524 (98.85%). Agreement still released the same incorrect FilePath proposal: consensus among correlated shallow programs is not a verifier. **The simpler single-atom policy made no wrong predictions and uses at most one atom.** The composed policy adds three correct rows but one wrong; choose policy according to cost and error risk, not just aggregate exactness. ShippingCode accounts for 493/524 rows; this narrow synthetic dataset is not broad spreadsheet competence. Six of nineteen included tasks have only one or two held-out rows. No model learned or weights modified. This is an implementation-independent baseline for a recurrent weight-space execution experiment, not a claim that neural execution helps.

All six frozen gates passed: (1) independent audit enumerated 23 eligible tasks, 19 included; 524 held-out rows and zero conflicting input references/duplicated demo rows; (2) composed 519 > 516 and 14; (3) 16/19 and 519/524 meet thresholds; (4) agreement meets 95% precision and 50% coverage; (5) independent character-run parser/interpreter replayed each program and row, rejected 76 altered receipts (4 per included task), repeated receipt bytes identical; (6) measured total CPU/RSS with all runs below 120 CPU seconds. Selection/fitting overhead is included in primary and repeat; audit includes mutation controls. Source clone acquisition excluded and no measured power. Per-arm cost not isolated; do not claim economic advantage.

Reproduce on an authorized local checkout of the pinned source; no upstream code execution. Keep receipt files private, including inferred programs/literals and output text.

```sh
git clone --no-checkout https://github.com/microsoft/prose-benchmarks.git /tmp/prose479
git -C /tmp/prose479 checkout --detach 8e3349ae8575c2615926b76170b287b6dddb5a73
(ulimit -t 120; python3 tools/x479_pbe.py /tmp/prose479 test /tmp/x479-test.json)
python3 tools/audit_x479_pbe.py /tmp/prose479 test /tmp/x479-test.json
(ulimit -t 120; python3 tools/x479_pbe.py /tmp/prose479 test /tmp/x479-repeat.json)
cmp /tmp/x479-test.json /tmp/x479-repeat.json
PYTHONPATH=. python3 -m unittest discover -s tests -p test_wsp_pbe.py
```

Next: compile the fitted source-slice/literal instruction contract into a recurrent tensor program with shared weights and an explicit character/position state. Compare full exact replay against the ordinary interpreter, including candidate synthesis cost and observation preprocessing, and audit the independently known wrong program rather than treat neural equivalence as proof of intended transformation. Test fresh shifted-length and separator cases before considering wider use; no point replacing a fast deterministic interpreter with expensive recurrence absent a measurable integration or reuse gain.

CPU: primary 3.960 s, repeat 3.247 s, audit 0.200 s. Primary peak RSS 16,640 KiB. Receipt digest `8041dbfd8ebd986384e0ce248c72a1909132d19952d488b7a57a2d334f128ab7`. Input file digests and cohort breakdown in [score.json](score.json).
