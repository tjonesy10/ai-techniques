# X205 planned: full-census FP32 schedule qualification

[Registered protocol](../../docs/fp32-full-schedule-protocol.md). Same pinned FP32 model as X204. Implementation and independent auditor compile and synthetic tests pass. No inference outcomes yet. Execute in equivalent X197 pinned environment from repository root, retaining cap failures.

```sh
for item in lexical-1 global-1 global-2 lexical-2; do
  policy=${item%-*}
  python -m tools.x205_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first "/tmp/x205-local/$item" "$policy" /tmp/x204-model/fp32.onnx || exit 1
done
python -m tools.x205_audit /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x198-local /tmp/x205-local /tmp/x205-local/audit.json
```

Historical QUINT8 lexical and global receipts are pinned in the source manifest, not a contemporaneous cross-precision performance test.
