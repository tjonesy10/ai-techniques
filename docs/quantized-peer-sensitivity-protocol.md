# X202: isolate padding, peer composition and row-order effects in dynamic INT8 inference

X198 observed 202 different stance or confidence-gate decisions after merely changing batch composition, despite exact token and model pins. Which execution dimensions actually cause drift? This is a controlled diagnostic reused from X197/X198, not fresh semantic quality. Use identical SciFact, X196 retrieval, X197 input/receipt hashes, MiniLM2 QUINT8 ONNX checkpoint, tokenizer/max256, CPU ONNX Runtime1.21.0, tokenizers0.21.1, NumPy2.2.6, two intra-op/one inter-op thread. All 1,873 input IDs and effective token hashes reconstructed against parent.

## Fixed design

Sort by (effective length, ID). Split into four contiguous rank quartiles using Python integer boundaries floor(n*i/4); select 12 lowest SHA256("X202/"+task_id) per quartile (tie ID). 48 anchors, exactly same inputs per condition. For each anchor choose short peers seven shortest by (length,ID) excluding anchor; long peers seven longest by reverse (length,ID) excluding anchor. Use pad token 1, attention mask for actual tokens, no semantic input change. Six conditions:
1. singleton tight length;
2. singleton padded to 256;
3. replicated batch8 same anchor in every row, fixed256 (inspect all rows for internal equality; target row0);
4. anchor row0 + short peers, fixed256;
5. anchor row0 + long peers, fixed256;
6. reverse exact batch from condition5, target last, fixed256.

Two independent processes, first in listed condition order, second reverse condition order, anchors same fixed ID order. Store all batch row input hashes and every output logit/stated stance/confidence gate; measure total and per-condition pack/infer/total, effective/padded tokens and peak RSS. Compare anchor singleton tight vs padded (padding-only), singleton padded vs replicated (shape/replication), replicated vs short/long (peer composition at fixed batch shape), short vs long (primary peer composition), long vs reversed long (row permutation only, map all rows). Compare repeated within-condition exact receipts; parent original lexical batch8 result descriptive. Absolute max/median logit change, count argmax and >=.90 nonneutral gate changes per anchor, quartiles and known annotation status. No new model weights, no source text redistribution, no source-relative accuracy extrapolation from n=48.

## Gates and audit

Primary peer-composition sensitivity is supported if fixed shape short vs long changes stance or gate for >=5/48 anchors, and audit passes. Separately test padding sensitivity and row-permutation invariance (all 48 target and 384 peer rows exactly equal, decisions separately). If sensitivity gate fails, retain negative. Do not assert that the quantization operator is causally isolated from all kernel implementation details; these interventions isolate input geometry/peer set on the chosen runtime. Independently reconstruct all 1,873 token hashes, anchors, peer selection, batch row order and counts, exact input geometry/mask, recompute probabilities/gates from stored logits, compare matching rows, receipt repeat and padding; six corrupted receipt controls. No second neural implementation. Cap 240s/3GiB per process; no energy, dollars or paid calls.
