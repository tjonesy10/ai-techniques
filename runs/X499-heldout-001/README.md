# X499: group-calibrated choices after recorded human clarification

**4/6 frozen gates; no adoption.** Group-level calibration gave much smaller candidate sets and achieved the specified group coverage, but a simple fixed top-two list preserved more intended outcomes. Six incorrect singleton suggestions survived group calibration. Do not auto-execute or assert intent based on narrowed candidate sets.

Pinned [ClarifyingQA data](https://github.com/krasheninnikov/clarifyingqa/blob/ac40666a8ba8616211589ebd2c29559a46b6d419/data/clarifyingqa.csv), human annotation dialogues, primary [paper](https://openreview.net/pdf?id=OE9V81spp6B). Original vague requests and clear alternatives from AmbigQA; human labelers supplied clarification questions/responses under assigned intents. No raw data redistributed. [Frozen protocol](../../docs/clarifyingqa-group-uncertainty-protocol.md), [freeze 3492a4c](https://github.com/tjonesy10/ai-techniques/commit/3492a4cbce9d22ac0ecbccad9c5963a0b2b33e2f). Three inconsistent groups excluded by predeclared eligibility; 608 groups, 1,761 replies: 304/152/152 groups, 886/460/415 replies in train/cal/test. Distinct normalized vague groups across all splits.

| Arm | Intent rows /415 | Outcome rows /415 | All outcomes covered groups /152 | Outcome options incl none (total) | Wrong singleton outcomes |
|---|---:|---:|---:|---:|---:|
| Vague-only | 152 | 158 | 1 | 830 | 257 |
| Response lexical | 360 | 361 | 108 | 830 | 54 |
| Learned top1 | 401 | 401 | 139 | 830 | 14 |
| Learned top2 | 414 | 414 | 151 | 1,232 | 0 |
| Full catalog | 415 | 415 | 152 | 1,693 | 0 |
| Ordinary row95 | 401 | 401 | 139 | 830 | 14 |
| Intent group95 | 409 | 409 | 147 | 963 | 6 |
| Outcome group95 | 409 | 409 | 147 | 963 | 6 |

Calibration used 95% finite-sample inclusive nonconformity threshold (max score minus target score), rows vs group maxima: 0.0003002 vs 0.435909. Identical alias-set equivalence left outcome threshold unchanged. Group calibration improves all-response group coverage 139→147 (96.71%), not the fixed top-two 151 (99.34%). Outcome options reduce 43.12% vs full catalog and 21.83% vs top2. 344 singleton outcomes, 338 correct, 6 wrong (1.74% of singleton suggestions); none were released. The top-two baseline occasionally has one distinct alias set (13 rows), no wrong singleton in this diagnostic, but is not a proof of safety. Answer-level equivalence rarely merged candidates and did not improve coverage here. Exact output equivalence may not preserve provenance or user intent.

Independent source-bound audit re-derived all group splits, candidate answer-set digests and 3,320 receipt counts, caught 830 altered targets/buckets, in addition to 1,245 selection/coverage mutation controls. Exact non-timing repeat including deterministic gzip receipt digest. CPU first run: fit+source parse 1.688s, calibration 0.673s, test 0.518s, peak RSS 169,516 KiB, Python 3.12 / sklearn 1.8.0, one BLAS thread. No new model forwards, no actual human follow-up, no paid compute/power measurement.

Limits: candidate catalog and candidate answer aliases are supplied annotations, not discovered by a worker, and these labels do not establish present-day answer truth. Fixed top2 and group-calibrated sets are conditional on known candidates. Calibration assumes future groups exchangeable with calibration groups; not guaranteed under shift. Training on other grouped annotations is not general conversational competence. Digests and receipts validate correspondence, not source factual correctness. No authority is granted by a recorded role-play reply.

Reproduce from repository root:
```sh
curl -fsSL https://raw.githubusercontent.com/krasheninnikov/clarifyingqa/ac40666a8ba8616211589ebd2c29559a46b6d419/data/clarifyingqa.csv -o /tmp/clarifyingqa.csv
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x499_group_clarification /tmp/clarifyingqa.csv
python3 tools/audit_x499.py runs/X499-heldout-001 /tmp/clarifyingqa.csv
```

Next: preserve top-two choices as a cheap default on this known-catalog task; require actual explicit resolution, not probability. Study an action-oriented revision-bound worker with **open-set candidate discovery** and deliberate missing-catalog cases; test whether query selection asks about the omitted distinction, rather than another confidence sweep on known options.
