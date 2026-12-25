# Local paired looped-model readiness, 2026-12-25 UTC

Preregistered before inference at 2652aa27e310d1a5dd600dd1f0528249d945d776.
All 24 pinned checkpoint/config/index/tokenizer/source files were verified
against publisher byte lengths and hashes. Two offline CPU processes, 4
threads each, BF16, 5 tokens. Both loaded with no missing or unexpected
weights; finite uncached logits at 1, 2, and 3 passes. A generic
Transformers model-type warning occurred for each custom local model class;
strict loading returned no missing, unexpected or mismatched weights.

| Measure | ARLoop-0.6B | PreNormLoop-0.6B |
|---|---:|---:|
| Cold model load, seconds | 1.436 | 0.702 |
| 1 pass, seconds | 0.114 | 0.118 |
| 2 passes, seconds | 0.227 | 0.205 |
| 3 passes, seconds | 0.329 | 0.345 |
| Peak process RSS, KiB | 3,794,208 | 3,791,256 |
| Cache max absolute difference | 0.125 | 0.1875 |
| Cache mean absolute difference | 0.020770 | 0.030122 |
| Cached vs uncached top token same | yes | yes |
| Predeclared cache criterion (mean <=0.03, max <=0.25, top1 match) | pass | **fail** |

Both predict " Paris" at 3 passes; both predict " capital" at one pass.
Two-pass ARLoop predicts " capital" and PreNorm predicts " also".
Single obvious completion, not an accuracy benchmark. Shallow passes
are early-exit ablations, no training at these fixed depths. Fixed order,
one observation per mode, cold-load and timing descriptive only. No
measured energy or cost per accepted task. Direct paid inference: none;
local compute and asset preparation are not zero-cost.

The PreNorm mean difference narrowly exceeds the registered tolerance.
Do not relax or re-score it as a pass. The immediate quality comparison
should use uncached inference in both, with an independent repeated cache
comparison on new fixed prompts before using cached deployment mode.
This is not a blocker requiring user action. Dependencies pinned: CPU
torch 2.8.0+cpu and [hashed extra wheels](../../tools/arloop_extra_requirements.txt).
Initial safetensors 0.7.0 resolution failed (transformers requires >=0.8.0);
fixed before preregistration and inference. A requested psutil 7.3.0 was
not published, so the resolved pre-inference pin is 7.2.2.

Reproduce using [readiness procedure](../../docs/arloop-cpu-readiness.md).
Check the original JSON receipts: both CPU processes completed; one
cache acceptance criterion failed. Model assets (4.66 GB stored FP32
weights total) and executable source are not vendored here.
