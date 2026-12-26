# X206 aborted: ONNX Runtime 1.21 MinMax collection limit discards calibration outputs

**Verdict:** static QDQ model construction aborted before evaluation. The pinned ONNX package installed, 96 source-disjoint unlabeled sample inputs and 12 batches independently verified, FP32 shape pre-processing produced the expected model, then official ORT1.21.0 quantization raised `ValueError: No data is collected.` No static model, no target inference, and no quality/efficiency gate evaluated. Preserve the outcome, do not reinterpret it as a failed static quantization quality test.

[Protocol](../../docs/static-qdq-invariance-protocol.md); registration `f98fd4e415e708316ca8f8529fcb0e3d84dccb9f`; frozen implementation `49624d6cd86ecd4de08ad656c9304f859e675e0f`. 508 eligible training claims, 837 evaluation source IDs excluded, exactly 32 fixed hash-selected training claims, 96 token pairs. The independent auditor reconstructed all rows, geometry and input/token hashes. Source calibration SHA `4bbcc2ea55bdbf4cfc30a1dea4f5bbba798487015f244978d003b8047b480bdf`, preprocessed model SHA `69950980c97725e5d3fcff5c3dd3fd7ae503745705c1bf2c039cc26b16ef1331`.

Guard observed 23.563s elapsed and peak sampled 3,872,724 KiB RSS (below 4GiB cap); preprocessing checkpoint 6.847s/1,829,320 KiB. Native model and target artifacts not redistributed. [Partial audit](partial-audit.json) and [failure receipt](failure.json).

**Root cause:** inspecting the installed pinned ORT `onnxruntime/quantization/calibrate.py` (`f921d19172a52ebd32ff4bcd02b7a5c32502603092153160286253dc6f4c2c9a` SHA), MinMax `collect_data` appends to `intermediate_outputs`, then if the configured accumulation limit is reached clears the list without first aggregating it. With the registered limit of one, every batch's reduced observations are discarded and the final no-data check raises. This explains the failure despite valid nonempty inputs; source code review, not a modified library or target result. The [official documented API](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html#static-quantization) expects MinMax calibration to collect observations. Next register a distinct attempt without this optional limit, exactly same sample and quantization settings, preserve the 4GiB build cap; no post-target tuning.

Failed build reproduction (same pinned X197 environment, official ONNX wheel):
```sh
python -m pip install --no-deps --no-index --target /tmp/x206-deps /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
PYTHONPATH=/tmp/x206-deps python -m tools.x206_guard /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x197-local/first /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x206-local/build
```


