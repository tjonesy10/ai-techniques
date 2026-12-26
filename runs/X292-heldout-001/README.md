# X292: source-grounded joint memory mutation proposal

Frozen commit `af74eb7603e42ea6b9c21462cb00e1f84000696d`. [Protocol](../../docs/sgd-mutation-proposal.md).
Original Schema-Guided Dialogue, ten fixed publisher train shards and three new test shards 004–006, 8,227 train / 1,895 calibration / 1,962 test turns. No X291 test dialogue overlap. Known service and intent plus actual text; candidates automatically enumerate exact spans and all noncategorical fields; no gold span or field injection at test. Non-single-literal-change conditions are HOLD targets, not necessarily unchanged state.

| Policy | Calibration ungated exact /302 | Test ungated exact /351 | Test correct releases | Test wrong releases |
|---|---:|---:|---:|---:|
| lexical | 174 | 250 | 0 | 0 |
| factorized | 241 | 288 | 0 | 0 |
| joint | 239 | 287 | 0 | 0 |

All 351 supported gold spans enumerable; top-three span recall 343/351 (97.7%). Factorized ungated exact 288/351 (82.1%), but all three thresholds null: no >=20 calibration releases reached 95% precision. **No learned autonomous release is supported.** Joint reranking does not improve the factorized proposer. Gate False ({'no_precision_loss': True, 'precision': False, 'recall': False, 'recall_gain': False, 'released': False, 'ungated_gain': False}); the vacuous no-precision-loss check with no releases is not evidence of reliable precision.

| Test service type | Supported | Lexical ungated exact | Factorized ungated exact | Joint ungated exact |
|---|---:|---:|---:|---:|
| seen | 76 | 65 | 65 | 65 |
| unseen | 275 | 185 | 223 | 222 |

Fit: 10.230 CPU s / 10.250 wall s, 1,049,621 bytes in local serialized scorer pair. Full test enumeration+all three policies: 5.198 CPU s, 5.215 wall s, 76,347 scored spans and 15,397 slot-span pairs. All setup, training, calibration, scoring and receipt writing 21.850 CPU s / 21.903 wall s, peak RSS 284,216 KiB. Accepted-outcome cost undefined (zero accepted); cannot claim cheap reliable memory. Source text, raw values and trained weights remain local. No power or external effects.

Independent auditor rejoined source state and validated 3,857 calibration+test rows, 11,571 ungated proposal receipts, calibration decisions, seven malformed controls. Full deterministic separate-process repeat produced byte-identical cal/test/threshold receipts and equal scorer hash. The independent audit checks ranking among stored top-three span scores, not every unarchived span score; full repeat rebuilds score digests. Exact replay does not independently replicate across new data. Source labels are publisher annotations, not truth of user intent. Next: evaluate actual model reranking and an explicit mutation/no-mutation gate on fresh disjoint source.

Restore receipts: `gzip -dk cal.jsonl.gz test.jsonl.gz`, then rerun independent auditor with pinned source files. Hashes:
- cal.jsonl: `f85383df65285b7e4d15ccc7d2d65653ca9932364fcacda64a3f6a5fafb707e5`
- test.jsonl: `1cec83aa42dd864f512ccfc1731475e36f3e7e1a92782e5460706b175122aa01`
- thresholds.json: `6bd8a36cbffbf3daba3d69d7d0823e48839a755595b11570480f7a0ce98ad7cf`

[Source attribution and license](NOTICE.md).
