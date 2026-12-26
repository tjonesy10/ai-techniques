# X208 planned: static QDQ retry

[Registered protocol](../../docs/static-qdq-calibrator-retry-protocol.md). Same X206 calibration sample and code, only omit faulty optional collection limit; exact prior calibration digest required before build. Installed pinned ONNX wheel in separate dependency directory. The child produced the pinned static model in 25.50s, own peak RSS 3,352,032 KiB, 249 constant-scale Q/DQ nodes; the guard raced at process exit and raised TypeError when /proc lacked RSS fields. Preserve [first guard receipt](guard-first.json). Guard-only fix handles empty status and is tested; confirm identical build under corrected guard, then serve the first exact pinned artifact. No target scored yet. Run from repository root:

```sh
PYTHONPATH=/tmp/x206-deps python -m tools.x208_guard /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x197-local/first /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x208-local/build
```

On completion freeze static model and calibration SHA before diagnostic; failure retains stage/log and does not alter cap or method.

```sh
python -m tools.x208_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x208-local/rep-1 forward /tmp/x208-local/build/static.onnx
python -m tools.x208_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x208-local/rep-2 reverse /tmp/x208-local/build/static.onnx
PYTHONPATH=/tmp/x206-deps python -m tools.x208_audit /tmp/scifact /tmp/x197-model /tmp/x208-local/build /tmp/x196-local/first /tmp/x197-local/first /tmp/x204-local /tmp/x208-local /tmp/x208-local/audit.json
```
