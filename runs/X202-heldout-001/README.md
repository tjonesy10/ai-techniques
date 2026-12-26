# X202: padding and batch peers affect fixed-token INT8 decisions; row permutation does not

**Verdict:** primary registered peer sensitivity threshold fails by one anchor: 4/48 short-vs-long peer set decisions changed, below 5/48. Independent audit passes. The interventions nonetheless demonstrate that merely fixing padded shape does not make inference batch-independent. Padding-only changes five decisions; fixed-shape replicated vs short peers changes seven. Replication of the exact padded input and reversal of the exact peer batch produce bit-exact equality.

[Protocol](../../docs/quantized-peer-sensitivity-protocol.md), preregistration `edc37d77f3eb29c9cfd9003bcaf95a53b2340e98`, implementation `7fd0dc847545f1b2cdd8658de21a398d6ecf7e09`. Same X197–198 quantized 82,823,063 B MiniLM2, CPU runtime ONNX Runtime1.21.0, NumPy2.2.6, tokenizers0.21.1, two intra-op and one inter-op. All 1,873 original inputs reconstructed, 48 anchors (12 per length quartile, selected by fixed hash; ranges 13–97, 114–154, 159–196, 209–256). Six interventions, repeat in reverse condition order. Model weights, anchor effective token IDs, attention semantics unchanged; exact geometry reconstructed.

| Comparison (48 anchors each) | Changed logits | Max / median absolute delta | Stance flips | Gate flips | Either decision flips |
|---|---:|---:|---:|---:|---:|
| padding | 41/48 | 1.2223 / 0.2126 | 4 | 1 | 5 |
| shape | 0/48 | 0.0000 / 0.0000 | 0 | 0 | 0 |
| short_vs_replicated | 48/48 | 1.2352 / 0.2306 | 5 | 2 | 7 |
| long_vs_replicated | 48/48 | 1.1536 / 0.2164 | 2 | 1 | 3 |
| peer_primary | 48/48 | 1.5921 / 0.2795 | 3 | 1 | 4 |
| row_order | 0/48 | 0.0000 / 0.0000 | 0 | 0 | 0 |

Reversing the long-peer batch gives 384/384 corresponding row logits bit-exact. The eight replicated rows yield 336/336 exact internal pair comparisons; padded singleton versus replicated target also 48/48 exact. Thus fixed shape/replication alone does not explain the X198 drift on this runtime. Peer change at fixed shape changes all anchor logits (short vs long median abs Δ0.2795); padding alone changes 41/48, including five label/confidence decisions. The primary flip gate fails despite real drift; no post-hoc promotion of the descriptive 7/48 fixed-shape short-vs-replicated contrast. The 48-anchor diagnostic cannot estimate population accuracy or establish quantization as the only underlying kernel mechanism.

| Condition | Effective tokens | Padded tokens | Total loop s (first/repeat) |
|---|---:|---:|---:|
| tight | 7,235 | 7,235 | 1.251 / 1.068 |
| pad256 | 7,235 | 12,288 | 1.936 / 2.129 |
| replicated | 57,880 | 98,304 | 15.449 / 15.833 |
| short | 10,739 | 98,304 | 17.384 / 19.232 |
| long | 93,251 | 98,304 | 14.269 / 14.567 |
| reversed | 93,251 | 98,304 | 13.880 / 16.075 |

All interventions total 65.810/70.035 s, RSS405,308/450,172 KiB. Runtime includes preparation, actual inference, dispatch and receipt serialization. Not matched useful-task throughput because repeated peer rows are deliberately diagnostic. No energy/dollar estimate. Independent auditor checked each source tokenization against X197, 576 batches, 3,264 row output receipts, exact geometry, probability/gate and six corrupted controls. All corresponding receipts exactly repeat despite reversed condition execution, audit 2.519 s. No independently implemented neural model.

**Recommendation:** qualify an execution profile (padding, batch composition, runtime) alongside weights. If exact per-request invariance is mandatory, use fixed isolated requests or validated static/per-example quantization rather than assuming length bucketing/fixed max length removes interaction. Need an actual FP32/static quant comparison to distinguish quantization mechanism, and full measured accepted-task throughput to select a serving policy.

[Audit](audit.json) • [source pins](source-manifest.json) • [first timing](first-timing.json) • [repeat timing](repeat-timing.json). Reproduce from the same pinned X196/X197 source/model/receipts, repo root:
```sh
python -m tools.x202_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x202-local/first forward
python -m tools.x202_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x202-local/repeat reverse
python -m tools.x202_audit /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x202-local/first /tmp/x202-local/repeat /tmp/x202-local/audit.json
```
