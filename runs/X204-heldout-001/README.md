# X204 planned: FP32 precision control

[Registered protocol](../../docs/fp32-quantized-invariance-protocol.md). FP32 artifact acquired locally and SHA256 matches publisher; synthetic planner test passed, no model forward/outcomes yet. Freeze verified model/runner/audit pins before actual scoring; run order:

```sh
for item in quint8-1 fp32-1 fp32-2 quint8-2; do
  precision=${item%-*}
  rep=${item##*-}
  order=forward; [ "$rep" = 2 ] && order=reverse
  python -m tools.x204_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first "/tmp/x204-local/$item" "$order" "$precision" /tmp/x204-model/fp32.onnx || exit 1
done
python -m tools.x204_audit /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x202-local/first /tmp/x204-local /tmp/x204-local/audit.json
```

Use pinned X197 ONNX runtime environment for these commands. FP32 downloadable from the pinned model revision in source manifest; if earlier local receipts unavailable, recreate the X196/X197/X202 runs before scoring.
