# X176: frozen cell ranker transfers to HiTab

**Registered transfer gate passes.** Without target training, the exact 1,560-byte X175 recipe raises complete annotated quantity-answer cells at five slots from 630/1,244 (50.64%) to 725/1,244 (58.28%), +7.64 points and 12.23% fewer selected representation bytes. Explicit supplied row/column hierarchy paths independently raise completeness to 811/1,244 (65.19%) but require 30.26% more bytes than fill at equal cell count. Both mechanisms are candidates; neither establishes operand order or semantic correctness.

[Protocol](../../docs/hitab-transfer-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json) · [execution notes](execution-notes.md). Registered c2c8ef0ab2979e68adc07df37eca7bd677872d67, original freeze 57b43d3490e31fa74d84ee8ca2f581e18995c9c7, corrected input-shape freeze fddba3bef0cf74e50a34ea2835349fbae245c14d; first failed setup 18 seconds, no scores/receipts saved. Same X175 TagOp data, features and fixed training recipe; model serialized SHA256 identical across replays. HiTab corrected test 1,584 questions. Quantity-answer: 1,244 eligible, 340 no quantity answer mapping; 1,516 target cells. Formula reference: 1,575 eligible, 9 no mapping, 1,882 references. Neither has invalid mapped coordinates in this release. No gold modality, formula, target coordinates or title-specific labels enter ranking. Candidate corpus restricted to known source table.

| Policy | Complete quantity @5 / 1244 | Micro recall | Selected bytes | Complete formula map @5 / 1575 |
|---|---:|---:|---:|---:|
| Flat | 445 | 35.62% | 266,918 | 519 |
| Header | 566 | 45.38% | 315,635 | 642 |
| Fill | 630 | 50.26% | 336,953 | 716 |
| Learned | 725 | 58.05% | 295,737 | 774 |
| Tree | 811 | 64.25% | 438,922 | 933 |

All quantity @5 policies select 6,220 cells and all formula @5 policies select 7,875. Learned @3 completes 597 and selects 177,305 bytes vs fill @5 630 and 336,953: fewer bytes but loses 33 complete cases, unlike X175. Tree @3 completes 611 at 262,452 bytes. Learned improves explicit-year 305→351/627, no-year 325→374/617, NSF 44→54/91, StatCan 498→593/943, but ToTTo declines 88→78/210; tree gains on ToTTo to 128. For arithmetic-labeled questions, learned 93/216 vs fill 73 and tree 89: overall tree performance does not imply better operands. Corrected annotations are not infallible; formula-map coverage is not ordered evidence.

Fit including train feature construction 14.07/14.23 s; all three test baseline/features 6.75/7.14 s; extra learned 0.738/0.780 s; tree construction+scoring 1.914/2.046 s; whole measured process 24.75/25.65 s, peak RSS 334,384/334,492 KiB. Timing components include different operations and should not be read as isolated standalone end-to-end latency. First unsuccessful run ~18 s. No watts. Audit independently reconstructs path representations and lexical ranks, validates learn scores/order and target coordinates. 7,920 rank lists, 56,380 coverage outcomes (2,819 eligible question-kind ×20 policies), six corrupted receipts rejected, exact repeated fit/rank output. Detailed source-dependent receipts remain local under C-UDA; only aggregate outputs and digests committed.

Next: learn explicit role order with supplied candidate set; combine hierarchy and learned ranking without target leakage, then test independent table source scope and end-to-end accepted outcomes.

```sh
python -m tools.x176_run /path/to/hitab /path/to/tatqa /tmp/x176-first
python -m tools.x176_run /path/to/hitab /path/to/tatqa /tmp/x176-repeat
python -m tools.x176_audit /path/to/hitab /tmp/x176-first /tmp/x176-repeat /tmp/x176-audit.json
```
[Aggregate audit](audit.json) · [Timing](timing.json) · [Repeat timing](repeat-timing.json).
