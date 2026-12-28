# Description-conditioned specialists: carve, restore, verify

Primary source: [Kohsuke Ide, December 2026](https://kohsukeide.github.io/blog/posts/carve-an-ability/); [MIT-licensed companion source at 20ff00c](https://github.com/KohsukeIde/carve-an-ability/tree/20ff00c532b13d7d56cb27829158f4f0654b4cc5). Source and setup reviewed 2026-12-28 UTC; no code executed, weights downloaded or findings reproduced.

## Evidence

The model generates task exercises from a short description. Activation magnitude weighted by output-vector norm ranks FFN units; contrast with other texts isolates task-specific candidates. A separate gradient-based method adds missing neurons using next-token KL divergence against the full model.

| Author-reported comparison | Outcome |
|---|---|
| Qwen3.5-27B, targeted versus random swap into a 50% FFN mask | GSM8K 21% → 73% versus 29% |
| Gradient-selected half | GSM8K 92%; document QA 90% versus full 98% |
| 30% FFN retention, before/after least-squares reconstruction | GSM8K 65% → 88% |
| Matched 10.4 GB uniform versus task-specific precision | Math 95% versus 94%; trivia 51% versus 15% |

The authors also report index transfer within related Qwen checkpoints, not arbitrary model alignment. Their shared-neuron subset performs poorly relative to the individual specialists: this is not evidence of a universal small reasoner. The refit changes output weights. Baseline quantization preserves broad skills better. Companion setup reports 141 GB GPUs and substantial reconstruction workspace, so reproducing the largest models is outside our current budget.

## Experiment candidate (not run)

1. Treat the immutable original and its checksummed mask as distinct artifacts. Start with a small open-weight dense text checkpoint we can actually load. Use benign arithmetic, document extraction and typed output; exclude any attempt to alter safety or instruction-following protections. Never run generated code without a real isolated, resource-limited sandbox.
2. Freeze disjoint exercise, calibration and test sets, including independently generated arithmetic with novel compositions and public document evidence questions. Hold out task families, not merely random examples. Compare unchanged base, random layer-matched mask, magnitude-only and ordinary-text masks, target activation rank, KL-guided restoration and uniform low-bit baseline. Include multiple seeds and fixed neuron budgets. Refitting is a separate trainable arm, if affordable.
3. Measure correct unique outputs, unrelated capability regressions, abstention, semantic validity, all calibration and inference time, peak RSS, checkpoint bytes and cost of fallback. Dense masking tests causal effects, not serving savings. Only physically compacted compatible tensors and measured runtime can establish reduced RAM or latency.
4. Compare a scheduler that selects a reversible specialist or full model by task against full-model inference and independently trained smaller specialists, including routing mistakes and recovery. Verify final answers independently. No automatic deployment or changes to user-facing permissions.

This investigation extends [frozen-weight adaptation](frozen-weight-adaptation.md), [tiny-model improvement](tiny-model-improvement.md), and [X416](../runs/X416-dev-001/README.md). The distinct opportunity is skill-selective capacity allocation inside an already trained model, not a proof that ability masks are independent, transferable to Dory/Inkling, or economically superior.
