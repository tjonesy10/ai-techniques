# X209: weight-only MatMul passes numerical gates but slower

**4/4 registered gates.** The symmetric four-bit MatMulNBits graph with FP32 activation accuracy qualifies on the reused 24-anchor diagnostic. All target outputs and peer rows bit-exact under padding, peer changes and row reordering, all 624 repeat outputs exact. 22/24 decisions agree with FP32 in all five conditions and both repeats; zero gate flips. Median maximum logit delta 0.289092, maximum 2.048724. X208 static activation QDQ agreed 16/24 at the same inputs. This is numerics, not factual quality.

| Export | File bytes | Diagnostic wall seconds (two repeats) | FP32 agreement |
|---|---:|---:|---:|
| FP32 (X204) | 328,649,957 | 53.39 / 71.46 | 24/24 |
| Static QDQ (X208) | 82,871,605 | 67.91 / 63.76 | 16/24 |
| Weight-only (X209) | 181,347,599 | 105.24 / 84.51 | 22/24 |

Weight-only file is 55.18% FP32; build 2.65 s/809,880 KiB; inference 529,644 / 526,948 KiB. Retaining 154 MB FP32 embeddings limits whole-file savings; smaller weights did not give a historical CPU speed advantage. Historical timings not simultaneous comparisons. No energy or price measurements. Independently verified all 36 eligible constant-weight MatMuls converted, 776 other nodes and 69 original initializers byte-exact, 72 new packed/scales, 1,873 source pair tokens, 240 batches/1,248 rows, six corruptions, exact repeat. No activation quantizer. CPU kernel internals not separately instrumented. Full-census quality and scheduling evaluation now warranted, but do not claim a throughput improvement.

### Reproduction

Registered commit fd2bdbb7e6f8184804b90a56f026da52f1c831bf, implementation 958d8e17a751fc181fa44666c0c49d33adb44a05, frozen checkpoint 72968ee050521376dc4157a918c9eeda9118e5f5. See [audit](audit.json).

```sh
PYTHONPATH=/tmp/x206-deps python -m tools.x209_guard /tmp/x204-model/fp32.onnx /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x209-local/build
python -m tools.x209_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x209-local/rep-1 forward /tmp/x209-local/build/weight-only.onnx
python -m tools.x209_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x209-local/rep-2 reverse /tmp/x209-local/build/weight-only.onnx
PYTHONPATH=/tmp/x206-deps python -m tools.x209_audit /tmp/scifact /tmp/x197-model /tmp/x209-local/build /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x204-local /tmp/x209-local /tmp/x209-local/audit.json
```

Use the pinned artifact, not a tuned replacement.
