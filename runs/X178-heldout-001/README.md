# X178: simple formulas without oracle cell candidates or operator

**Negative result. Both registered overall gates fail.** X177 correctly ordered 84/104 privileged exact pairs; removing oracle pair and operator exposes the actual bottleneck. At forced proposal coverage, role-specific rankers recover the unordered set on 24/104 vs tree top-two 19/104, but order+operator exactness is only 7/104 vs simple tree+descending numeric 18/104. The selective rule holds every one of the 1,584 questions. This is not a successful end-to-end system.

[Protocol](../../docs/hitab-end-to-end-binding-protocol.md) · [registration](preregistration.json) · [pin](source-manifest.json). Register 865630ed1f9e86a751ee187e2375356bdfdba612; freeze 398b0c8c9dd7a23de8b0ac8260915753302fe01e. Train 7,417 questions (6,999 OTHER, 141 subtraction, 277 division), 59,936 numeric candidates for the 418 role-labeled examples, 418 positives each role. Test all 1,584 (104 supported, 1,480 OTHER) from corrected table-disjoint reused test, no gold op/coordinates or labels during inference. OTHER means outside the restricted two-cell grammar, not necessarily bad questions. Two role logistic models 2,254 bytes each; question-only intent model 775,533 bytes; orientation 2,916 bytes. Intent forced predicts correct operator 99/104; actual .70 gate accepts 56/104 eligible, 16/1,480 OTHER (98.92% raw rejection). High intent accuracy alone does not establish exact operand grounding.

| Forced diagnostic (eligible) | Accepted /104 | Unordered exact set | Ordered formula exact |
|---|---:|---:|---:|
| Tree + numeric | 103 | 19 | 18 |
| Tree + orientation | 104 | 19 | 14 |
| Learned roles | 104 | 24 | 7 |

| Actual gate | Accepted all /1584 | Correct exact | Incorrect accepted | Eligible coverage | OTHER rejection |
|---|---:|---:|---:|---:|---:|
| Tree + numeric | 71 | 10 | 61 | 55/104 | 98.92% |
| Tree + orientation | 72 | 9 | 63 | 56/104 | 98.92% |
| Learned roles | 72 | 6 | 66 | 56/104 | 98.92% |
| Selective learned | 0 | 0 | 0 | 0/104 | 100% |

Exact expression arithmetic equality coincides with exact annotated formula scores in this sample; this is not a final-answer metric (percentage presentation and rounding are distinct). Same candidate universe, role shortlist adds 142,899 valid pair candidates evaluated from 186,664 numeric candidate cells over 1,584 questions. The actual intent gate rejects most unsupported queries but accepts many semantically wrong proposals; the stricter margin gate eliminates all work, not useful reliability. The role models rank cells independently and fail to distinguish complementary roles even when they find both cells. Pair structure must be learned jointly or supplied via independently grounded constraints. No threshold tuning on this test.

Fit incl training inputs/features 3.137/2.698 s, entire test scoring 7.830/7.742 s, full CPU 12.516/11.902 s, peak RSS 288,140/288,368 KiB. Components measured separately (candidate features ~4.71/4.63 s; baseline order ~.78/.77s; learned roles ~1.01/1.03s), not isolated deployment latency. All 9,001 source formulas audited; 1,584 ×7 = 11,088 policy decisions counted before stratum expansion; six corruptions rejected and model/predictions digest exact on repeat. Independent numeric-coordinate and BM25 rank reconstruction, allowed pair search and arithmetic checks, not independently reimplemented fit. All question-level receipts local, C-UDA. No external actions, no power claim. Next investigate joint pair compatibility and conditional constraints on disjoint external labels or fresh dev/test, not just tuning a confidence threshold.

```sh
python -m tools.x178_run /path/to/hitab /tmp/x178-first
python -m tools.x178_run /path/to/hitab /tmp/x178-repeat
python -m tools.x178_audit /path/to/hitab /tmp/x178-first /tmp/x178-repeat /tmp/x178-audit.json
```
[Audit](audit.json) · [Timing](timing.json) · [Repeat](repeat-timing.json).
