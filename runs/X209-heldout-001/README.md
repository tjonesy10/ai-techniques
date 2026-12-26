# X209 planned: weight-only 4-bit MatMul

[Registered protocol](../../docs/weight-only-nbits-invariance-protocol.md). Build succeeded in 2.65s, peak 809,880 KiB. Freeze 181,347,599-byte artifact (55.18% FP32). Graph audit: 36 eligible MatMulNBits, 776 other nodes, 69 unchanged initializers, 72 new packed weight/scale initializers; all unchanged compared byte-for-byte. No target inference yet.

```sh
PYTHONPATH=/tmp/x206-deps python -m tools.x209_guard /tmp/x204-model/fp32.onnx /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x209-local/build
python -m tools.x209_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x209-local/rep-1 forward /tmp/x209-local/build/weight-only.onnx
python -m tools.x209_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x209-local/rep-2 reverse /tmp/x209-local/build/weight-only.onnx
PYTHONPATH=/tmp/x206-deps python -m tools.x209_audit /tmp/scifact /tmp/x197-model /tmp/x209-local/build /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x204-local /tmp/x209-local /tmp/x209-local/audit.json
```

Do not modify model or gates on seeing target. Retain negative and stop if caps reached.
