# X204: FP32 control isolates a practical precision-dependent stability difference

**Verdict: all three registered gates pass.** For the same 24 fixed source inputs, replacing short peers with long peers at unchanged padded shape changes every QUINT8 anchor vector and 3/24 stance or confidence-gate decisions. The publisher FP32 export changes none of the logits (bit-exact), either for peer substitution or singleton padding. In two separate processes for each precision, all 624 corresponding row receipts are bit-exact. This is a practical matched-export control, not proof of an individual internal quantization operator.

[Protocol](../../docs/fp32-quantized-invariance-protocol.md); registration `25b57201e18aed655e3af7d6fe94a3004bc4d12f`; implementation `50b88c9a1298e4e8c77ea5dbd0368c05e21fd558`. Same 1,873 X197 source input/token hashes reconstructed, 24 anchors fixed by X202 rank quartile/hash before measurement. Same publisher MiniLM2 revision, ORT1.21.0 CPU 2/1 threads, model/tokenizer/source hashes pinned. Both actual exports use identical input geometry, mask, and dispatch. Four separate processes in registered alternating order.

| Precision | Comparison | Changed logit vectors | Max / median absolute logit delta | Stance or gate flips |
|---|---|---:|---:|---:|
| quint8 | padding | 21/24 | 1.22232094/0.21370319 | 1 |
| quint8 | peers | 24/24 | 1.59206274/0.34071696 | 3 |
| quint8 | order | 0/24 | 0.00000000/0.00000000 | 0 |
| quint8 | row_order_all | 0/192 | 0.00000000/0.00000000 | 0 |
| fp32 | padding | 0/24 | 0.00000000/0.00000000 | 0 |
| fp32 | peers | 0/24 | 0.00000000/0.00000000 | 0 |
| fp32 | order | 0/24 | 0.00000000/0.00000000 | 0 |
| fp32 | row_order_all | 0/192 | 0.00000000/0.00000000 | 0 |

Results identical on both repeats for all interventions. QUINT8 short/long median delta 0.340717, above 0.01 gate; FP32 maximum delta 0, below 1e-4 gate. The change is large relative to FP32 rounding tolerance. Quantized vs FP32 at equal geometry differs on 0/24 tight, 1/24 padded, 3/24 short and 2/24 long/reversed decisions. This does not establish which output is correct. No fresh semantic accuracy sample or universal invariance claim.

| Precision | Model bytes | Total s (first/repeat) | Peak RSS KiB (first/repeat) |
|---|---:|---:|---:|
| fp32 | 328,649,957 | 53.39/71.46 | 694,040/766,268 |
| quint8 | 82,823,063 | 24.67/25.36 | 418,264/448,016 |

Diagnostic QUINT8 runs are about 2.16x and 2.82x faster than FP32 and model bytes are 74.8% smaller; FP32 peak RSS is higher. Timing includes load/hash, prep, packing, repeated peer inference and receipts; deliberately repeated peers are diagnostic, not useful-task throughput. No energy or cost measurement. Exact matching X202 subset all 624 corresponding model rows. Independent audit recomputed source/token hashes, all 480 batches, 2,496 model rows, geometry/labels/gates and six deliberate corruptions; audit 2.591s. No second neural implementation.

**Prior evidence:** ONNX Runtime maintainers already documented this behavior in [issue #10111](https://github.com/microsoft/onnxruntime/issues/10111) (January 2022), explaining that dynamic activation quantization depends on the forward-pass data range; see also the [official static/dynamic quantization guidance](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html#method-selection). X204 quantifies the effect on this specific model, not a newly discovered mechanism.

**Recommendation:** qualify an execution profile, not merely a model checkpoint. On this specific export/runtime FP32 provides batch/padding invariance at a real memory/latency cost. Run X205 full-census schedule qualification to see whether stability and useful-task throughput survive the actual workload; then evaluate practical batch-invariant low-bit methods, rather than globally banning quantization. Model scores are never independent factual permission.

[Audit](audit.json) • [source pins](source-manifest.json) • [QUINT8 first](quint8-1-timing.json) • [FP32 first](fp32-1-timing.json) • [FP32 repeat](fp32-2-timing.json) • [QUINT8 repeat](quint8-2-timing.json).

```sh
for item in quint8-1 fp32-1 fp32-2 quint8-2; do
  precision=${item%-*}
  rep=${item##*-}
  order=forward; [ "$rep" = 2 ] && order=reverse
  python -m tools.x204_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first "/tmp/x204-local/$item" "$order" "$precision" /tmp/x204-model/fp32.onnx || exit 1
done
python -m tools.x204_audit /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x202-local/first /tmp/x204-local /tmp/x204-local/audit.json
```


Use pinned X197 ONNX environment and locally reconstructed source/parent receipts. No raw source redistributed.
