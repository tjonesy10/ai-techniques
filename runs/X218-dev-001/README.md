# X218: controlled text drift and verified model fallback

**4/4 preregistered gates.** On 112 selected email observations from the pinned X216 schedules (16 per seven event kinds), we tested six paired variants: canonical, case/whitespace, meaning-preserving paraphrase, explicit negation, conflicting revision/family/operation, and extra conflicting anchor. This is a controlled synthetic language stress test, not a new source holdout or independent human paraphrase set. The candidate received only randomized opaque IDs, visible email text/header/filenames and previously known family, not original labels or variant names. Model is actual pinned FP32 MiniLM2 NLI, two directions with >=0.90 winning entailment, computed only when reversible canonical equality failed.

| Policy | Canonical correct | Format correct | Paraphrase correct | Invalid accepted (336) |
|---|---:|---:|---:|---:|
| Strict parser | 112/112 | 0/112 | 0/112 | 0 |
| Header-only proposer (unsafe diagnostic) | 112/112 | 112/112 | 112/112 | 336 |
| Normalized text equality | 112/112 | 112/112 | 0/112 | 0 |
| NLI fallback | 112/112 | 112/112 | 89/112 | 0 |
| Structural guard + NLI | 112/112 | 112/112 | 89/112 | 0 |

Guarded candidate accepted 89/112 paraphrases (79.46 percentage points over normalization), correctly abstained on the other23 and had zero wrong valid accepts. All 336 explicit invalid variants rejected. NLI-only achieved same scores on this controlled set, so additional guard did not improve accuracy here. Paraphrase by kind: all16 each received/approved/invalidated/revised/closure, 3/16 opening and 6/16 internal decision. All 672 receipts, 3,360 policy outcomes, 896 actual NLI pairs, 6 deliberate receipt corruptions and exact-repeated logits/receipts, independent typed outcome and probability/pair audit. No actual business state change or communication.

Model 328,649,957 bytes, full worker wall 19.016/10.000s, model inference16.431/8.796s; cheap deterministic proposal/equality 0.0232/0.0182s; model load+tokenize0.935/0.700s. Peak591,596/594,484 KiB; 31,172 effective tokens,31,280 padded per repeat. Preparation0.278s, audit0.0176s, no API/power cost. Full-system cost includes invalid attempts. Header-only shows apparent coverage can be dangerously misleading. The explicit structural guard would have skipped 320 of 448 fallback rows (896→256 pairs) on descriptive replay with unchanged decisions; must measure actual changed batching and runtime before claiming speed gains (next X219).

A 0.90 NLI posterior is **not authorization** or proven calibration. Synthetic wording patterns, known prior case family, exact structured header, limited contradiction types, no general conversation, unknown senders, ambiguous review epoch or malicious proof of provenance. Need fresh independently written alternatives and state-binding before considering real policy release.

## Reproduce

[Protocol](../../docs/vendor-observation-drift-protocol.md), [manifest](source-manifest.json), [audit](audit.json), [timing](timing.json). Registered 7a3c91a6bc1fd642dbc75fa381ee11e4ab232558; frozen eecc83eb66e05355307b05c8471e55ff8e7cd1be. Regenerate X216 pinned reference and X205 pinned FP32 model/tokenizer; use Python environment ONNX Runtime1.21.0, tokenizers0.21.1, numpy2.2.6.

```sh
python -m tools.x218_prepare /tmp/x216/ref runs/X218-dev-001/source-manifest.json /tmp/x218/prepare
python -m tools.x218_run /tmp/x218/prepare/visible.json /path/to/fp32.onnx /path/to/tokenizer runs/X218-dev-001/source-manifest.json /tmp/x218/first
python -m tools.x218_run /tmp/x218/prepare/visible.json /path/to/fp32.onnx /path/to/tokenizer runs/X218-dev-001/source-manifest.json /tmp/x218/repeat
python -m tools.x218_audit /tmp/x218/prepare /tmp/x218/first /tmp/x218/repeat runs/X218-dev-001/source-manifest.json /tmp/x218/audit.json
```
