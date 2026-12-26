# X206 planned: static QDQ diagnostic

[Registered protocol](../../docs/static-qdq-invariance-protocol.md). Pinned ONNX wheel downloaded and publisher SHA checked, calibration sample construction and separate audit tested with synthetic inputs. No calibration or model inference outcome yet. Source pins include SHA for FP32, original data, parent receipts, and exact historical diagnostic receipts. Build with a guard and separate dependency directory in pinned X197 environment (no upgrade of existing ORT). Run from repository root:

```sh
python -m pip install --no-deps --no-index --target /tmp/x206-deps /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
PYTHONPATH=/tmp/x206-deps python -m tools.x206_guard /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x197-local/first /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x206-local/build
```

Freeze source-manifest static model/calibration hashes from completed build before diagnostic inference. On failure retain progress/build log and failure reason, do not substitute post-hoc calibration.

```sh
python -m tools.x206_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x206-local/rep-1 forward /tmp/x206-local/build/static.onnx
python -m tools.x206_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x206-local/rep-2 reverse /tmp/x206-local/build/static.onnx
PYTHONPATH=/tmp/x206-deps python -m tools.x206_audit /tmp/scifact /tmp/x197-model /tmp/x206-local/build /tmp/x196-local/first /tmp/x197-local/first /tmp/x204-local /tmp/x206-local /tmp/x206-local/audit.json
```
