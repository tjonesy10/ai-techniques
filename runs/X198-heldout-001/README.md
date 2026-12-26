# X198: registered, not measured

[Protocol](../../docs/quantized-length-batching-protocol.md) · [registration](preregistration.json) · [source manifest](source-manifest.json).

Next implement and freeze the three deterministic batch permutations; do not report modeled padding as actual serving speed. Baseline replay from X197 and independent repeat of each policy. Model hash and original receipts pinned. Repository contains all preceding code, not raw data or model. If local state is unavailable, recover from [X196](../X196-heldout-001/README.md) and [X197](../X197-heldout-001/README.md).

Model acquisition: publisher ONNX path in manifest, local model.onnx; config.json, tokenizer.json, tokenizer_config.json, README.md pinned at same revision. Install pinned onnxruntime 1.21.0, tokenizers 0.21.1 and numpy 2.2.6 in local virtualenv if absent. Batch8 dynamic quantization may depend on co-batched inputs; preserve exact effective IDs, record batch memberships, compare logits and release decisions separately from aggregate accuracy. No clinical or automated fact release.
