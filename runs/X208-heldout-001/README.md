# X208: static QDQ fixes batch dependence, fails FP32 agreement

**3/4 registered gates.** Removing the defective optional MinMax collection limit produced a repeatable static S8S8 QDQ graph. The file is 82,871,605 bytes, 25.22% of the publisher FP32 export (328,649,957 bytes). All 249 QuantizeLinear/DequantizeLinear nodes use constant scales and zero-points; there are no dynamic quantization nodes. The same calibration, preprocessed graph and final model hashes were reproduced exactly on a separate build.

On both forward and reverse diagnostic passes, all 24 target logits were bit-exact under padding, short/long peers and row reordering (including all 192 reordered peer rows per pass). All 624 row outputs repeated byte-for-byte. This fixes the batch dependence observed for dynamic QUINT8 in X204, but it does **not** preserve cross-precision numerical decisions. Each of the five conditions had 8/24 stance disagreements with FP32 (16/24 agreement vs registered >=22/24), no gate disagreements. Median maximum absolute logit difference 0.531314; maximum 2.778249. FP32 is a numerical reference, not a truth label. This is not a new quality holdout or evidence of higher factual accuracy.

| Precision (historical X204 or X208) | Model bytes | Wall seconds, two diagnostic repeats | Peer-driven target decision flips |
|---|---:|---:|---:|
| Publisher FP32 | 328,649,957 | 53.39 / 71.46 | 0/24 |
| Publisher dynamic QUINT8 | 82,823,063 | 24.67 / 25.36 | 3/24 |
| Local static QDQ | 82,871,605 | 67.91 / 63.76 | 0/24 |

Static inference peak RSS 667,928 / 715,732 KiB. Different execution times were collected in separate runs, not a matched contemporary speed trial; the static graph did not show a historical speed advantage. Full-census static qualification is not supported by the diagnostic gate; next isolate weight-only quantization (FP activations). No power measurements or USD estimates.

### Construction and audit

First child build completed in 25.50 s at own peak 3,352,032 KiB. The original guard raced at child exit and raised TypeError when a zombie process lacked RSS fields. Preserve [first guard receipt](guard-first.json). A guard-only fix handles empty status, tested before inference; a separate build completed normally in 24.01 s at own peak 3,773,084 KiB under the registered 4 GiB cap. Both [first build](build-first.json) and [repeat build](build-repeat.json) report identical static, preprocessed and calibration digests. Served the original frozen artifact, not a tuned replacement.

Independent [audit](audit.json) rederived 96 source-disjoint training calibration pairs/12 batches (508 eligible training claims, excluded 837 evaluation documents), verified all 1,873 source inputs, 240 batches and 1,248 row outputs, fixed graph constants and all decisions; rejected six corrupted receipts. This is receipt verification, not independent model inference.

### Reproduction

Registered protocol [X208](../../docs/static-qdq-calibrator-retry-protocol.md); original implementation commit 3f38d69a81d72c9d1a6cfca1bb84d3f7e45ccaa3, frozen model and corrected guard commit c03828b51d655804e6623acb7789bd07e1adf1d6. The output model is regenerated locally; model/source files and raw receipts are not committed.

Run from repository root:

```sh
PYTHONPATH=/tmp/x206-deps python -m tools.x208_guard /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x197-local/first /tmp/x206-wheels/onnx-1.17.0-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl /tmp/x208-local/build
```

On completion verify model and calibration SHA against the frozen manifest; failure retains stage/log and does not alter cap or method.

```sh
python -m tools.x208_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x208-local/rep-1 forward /tmp/x208-local/build/static.onnx
python -m tools.x208_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first /tmp/x208-local/rep-2 reverse /tmp/x208-local/build/static.onnx
PYTHONPATH=/tmp/x206-deps python -m tools.x208_audit /tmp/scifact /tmp/x197-model /tmp/x208-local/build /tmp/x196-local/first /tmp/x197-local/first /tmp/x204-local /tmp/x208-local /tmp/x208-local/audit.json
```
