# X207: boundary-ranked FP32 fallback corrects numerical discrepancy but misses semantic noninferiority

**Verdict: four of five registered gates pass.** Recomputing 469/1,873 inputs selected by the fixed combined decision-boundary ranking corrects 152/189 (80.42%) of the QUINT8-vs-FP32 decision disagreements; eight matched random policies correct 25.00% on average. However, known-source stance is 187/339 versus the better all-quantized baseline 194/339, a 2.0649 percentage-point drop just outside the registered 2pp gate. Strict accepted correct count rises to 26, but precision is 26/42. Do not equate matching FP32 with better factual accuracy.

[Protocol](../../docs/precision-cascade-protocol.md); registration `649cd58f6ddce5231d306b022c43bf23800ca248`; frozen implementation `99bb3b948441c6586a5098b3f8ec5fd3f6a04cc3`; reference audit pin `d4736644029003b2ac1f4ffc345d7d95301f2ff2`. Actual historical X198 global QUINT8 and X205 global FP32 same exact pair IDs/output vectors, FP32 verified batch-invariant in original census. Score ranks inputs by distance to argmax/confidence decision boundaries; no labels or full precision results used for selection, no training. Reused workload, not fresh generalization.

| Policy/budget | FP32 rows | Remaining differences | Recovered | Known stance | Strict precision count | E2E gated | Modeled extra FP32 padded tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| all_quant/0 | 0 | 189 | 0.00% | 194/339 | 24/38 | 21/188 | 0 |
| all_fp32/1873 | 1873 | 0 | 100.00% | 188/339 | 25/39 | 22/188 | 282,032 |
| margin/10 | 188 | 120 | 36.51% | 190/339 | 24/38 | 21/188 | 32,008 |
| margin/25 | 469 | 66 | 65.08% | 185/339 | 24/38 | 21/188 | 80,016 |
| margin/50 | 937 | 33 | 82.54% | 188/339 | 27/45 | 23/188 | 155,184 |
| margin/75 | 1405 | 5 | 97.35% | 188/339 | 27/42 | 24/188 | 224,032 |
| gate/10 | 188 | 136 | 28.04% | 194/339 | 25/40 | 22/188 | 28,792 |
| gate/25 | 469 | 56 | 70.37% | 179/339 | 25/39 | 22/188 | 74,536 |
| gate/50 | 937 | 37 | 80.42% | 180/339 | 25/39 | 22/188 | 143,512 |
| gate/75 | 1405 | 15 | 92.06% | 182/339 | 25/39 | 22/188 | 211,560 |
| combined/10 | 188 | 110 | 41.80% | 190/339 | 27/41 | 23/188 | 31,544 |
| combined/25 | 469 | 37 | 80.42% | 187/339 | 26/42 | 23/188 | 77,384 |
| combined/50 | 937 | 0 | 100.00% | 188/339 | 25/39 | 22/188 | 153,296 |
| combined/75 | 1405 | 0 | 100.00% | 188/339 | 25/39 | 22/188 | 224,544 |

At the registered 25% budget, the combined rank exceeds random mean by 55.42pp of discrepancy recovery; random range 21.16–29.10%. The descriptive 50% combined condition recovers all 189 disagreements, producing exactly the same stance/gate decisions as all-FP32 on this reused census. This does **not** mean the model's logits match where QUINT8 is retained, or that the policy generalizes to another dataset. The stronger source annotation performance of all-QUINT8 global is not a reliable general claim either: both profiles remain weak at verified evidence binding.

Actual model files total 411,473,020 B if both copies resident on disk; not measured peak RAM. Extra high-precision inference at 25% would pack 77,384 padded tokens versus 282,032 for all-FP32 (27.44%), in addition to all QUINT8 tokens. No subset inference or measured deployment latency/cost was run. The replay itself took 1.034/1.214s, audit 4.297s; no power estimate. All 46 policy/budget cases, 172,316 routed receipts across two independent runs, 3,746 source model receipts, and six deliberate corruptions independently checked; exact repeat. [Audit](audit.json), [source pins](source-manifest.json), [first timing](first-timing.json), [repeat timing](repeat-timing.json).

**Decision:** retain the numerical result, but no deployment adoption. Test a distinct external text task and separate source-verified quality selection before a costly actual precision fallback trial. If absolute replay reliability is the objective, X205 qualified FP32 and X206 explores static calibration; a numerical cascade that needs both checkpoints can defeat the RAM goal.

```sh
for rep in first repeat; do
  python -m tools.x207_run /tmp/x198-local /tmp/x205-local "/tmp/x207-local/$rep" || exit 1
done
python -m tools.x207_audit /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x198-local /tmp/x205-local /tmp/x207-local/first /tmp/x207-local/repeat /tmp/x207-local/audit.json
```


