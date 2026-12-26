# X198: length-aware scheduling for quantized evidence inference

X197 used real pinned 83 MB MiniLM2 QUINT8 CPU inference over 1,873 unique source/claim sequence pairs, 281,216 effective tokens and 472,411 padded tokens. X126 separately showed dynamic quantization changes logits with batch composition. Can a cheaper batch schedule preserve reliable semantic behavior? This is a reuse of X197 inputs, not a fresh independent quality benchmark.

## Matched schedule and budget

Use precisely X197 model/data/token hashes, query/source modes, max256, only-first truncation, premise/hypothesis order, ONNX Runtime1.21.0, tokenizers0.21.1, NumPy2.2.6, CPU 2 intra-op and 1 inter-op, batch8. Reconstruct all inputs and exact effective unpadded token IDs, prove they match parent receipts. Score three policies, same 1,873 task IDs, no extra attempts:
- lexical task-ID order (baseline, replay X197, compare exact previous output if runtime matches);
- global sorted effective length then lexical task ID (offline lower-envelope of padding; not online latency);
- fixed windows of 64 consecutive original task IDs; sort only inside each window by effective length then ID (bounded reordering, does not model real arrival times).

Sort local output receipts back to original IDs prior to comparison; log actual dispatch order and per-batch padded length; same model, no altered input or labels for schedule. Repeat each policy in independent process, identical schedule per repeat; measure load, input prep, tokenization, sorting, inference, total, peak RSS, padded/effective tokens. No user calls or power measurement. Max240s/3GiB each replay; no package/model substitutions without a separate registration. If baseline reconstructed logits differ across environments, record drift, use fresh matched same-environment baseline for paired comparisons, and retain the original difference.

## Gates and outcomes

Primary global vs baseline: >=25% reduction in padded tokens, <=0.80× measured total wall time in both matched repeats, known-source top3 exact stance accuracy loses no more than 2pp, and >=0.98× baseline correct strict annotated nonneutral proposals. Also measure end-to-end top3 positive claim stance+rationale and confidence-gated recall, all mode/label confusion, unannotated proposal counts, mutation of argmax and .90 confidence gates, max/median absolute logit delta. **Separate deployment transparency gate:** all 1873 stance and gate decisions identical to matched baseline; if any differ new scheduling cannot be considered semantically transparent without validation. Window64 policy same metrics, no switching primary after outcome. No label-derived routing. No autonomous release: X197 confidence precision failed. Quality, actual throughput, and semantic invariance separately reported. Consider memory, padding, rate of correct outcomes per measured second; no dollar estimates or real production queue latency.

## Audit and repeat

Independently reconstruct all effective token lengths/IDs from pinned source and model, derive expected schedules, compare receipts and exact batch boundaries and padding sums, manual confidence/label/rationale counts using X197 independent evaluator conventions; compare actual logits across matching IDs and repeats. Reject six deliberate corruptions covering schedule/order, missing/duplicate IDs, token length, padding, argmax/gate, and model receipt. Explicitly state no independent neural implementation. Source, model, receipts local; aggregate only. Record if quantization changes logits despite identical unpadded tokens.
