# X219: guard-first actual model inference

**4/4 registered gates** on the identical X218 synthetic development fixture. Reused all 672 observations without changing the model, thresholds, candidate fields, structural guard or final decisions. Two fresh full and two guard-first processes, alternating full/guard/guard/full, same FP32 CPU model and length-sorted batch size 8, 2 intra-op threads. Only job scheduling changed; fail the cheap deterministic guard before forming model pairs.

| Metric | Model first | Guard first |
|---|---:|---:|
| Actual bidirectional pairs per run | 896 | 256 |
| Effective tokens | 31,172 | 8,022 |
| Correct true paraphrases | 89/112 | 89/112 |
| Wrong or invalid accepts | 0 | 0 |
| Median worker wall, seconds | 12.366 | 3.817 |
| Median actual inference, seconds | 10.735 | 2.569 |
| Peak RSS across two runs, KiB | 595,208 | 591,728 |

All 672 guarded decisions match, all 768 corresponding logits bit-exact despite changed length-based batch membership, and each policy's receipts exactly repeat. All six deliberately corrupted receipts rejected. 71.43% fewer actual pairs, 74.27% fewer effective tokens, 69.13% lower median end-to-end elapsed time (including model hash, model load, tokenize/forward and output). Same 328,649,957-byte model; negligible peak-RSS change. The 320 skipped fallback rows had no potential to change the guarded policy. No general quality gain or new language holdout; all invalid examples remain controlled X218 perturbations. No energy or real business action measurement. Prefer cheap rejection and normalization before costly models where validated; harder natural language and authenticated origin remain open.

## Reproduce

[Protocol](../../docs/vendor-observation-guard-scheduling-protocol.md) · [manifest](source-manifest.json) · [audit and individual timings](audit.json). Registered 2ed22505b39db96c478c2bf8decdf81f30ecefdc; worker frozen d8e44a5c269bd9cd5abc2f8392ea801a4ccbeb9b; audit pin correction 5ca8a59ddd21e0443074d3c15e89f9030f373492 before reading outcomes (parent source tape vs prepared fixture hashes). See X218 for source regeneration and pinned model. Worker diff only documentation and guard on model job creation.

```sh
prep=/tmp/x218/prepare
model=/path/to/fp32.onnx
tok=/path/to/tokenizer
man=runs/X219-dev-001/source-manifest.json
python -m tools.x218_run "$prep/visible.json" "$model" "$tok" "$man" /tmp/x219/b1
python -m tools.x219_run "$prep/visible.json" "$model" "$tok" "$man" /tmp/x219/g1
python -m tools.x219_run "$prep/visible.json" "$model" "$tok" "$man" /tmp/x219/g2
python -m tools.x218_run "$prep/visible.json" "$model" "$tok" "$man" /tmp/x219/b2
python -m tools.x219_audit "$prep" /tmp/x219/b1 /tmp/x219/g1 /tmp/x219/g2 /tmp/x219/b2 "$man" /tmp/x219/audit.json
```
