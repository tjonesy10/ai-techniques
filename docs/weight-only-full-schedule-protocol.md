# X210: full workload qualification of weight-only four-bit NLI

X209 passes a 24-anchor numerical diagnostic, but its historical timings are slower. Compare the exact pinned X209 weight-only artifact with the original FP32 export on the complete reused X197 SciFact census, no new quality holdout. Rebuild from the pinned sources when local caches are lost. Require the frozen X209 graph digest; no quantization alternatives. Reconstruct all source inputs from the exact X196 retrieval receipt and pinned tokenizer/data, independently audit against the raw corpus and annotation rules. No use of X197 logits is necessary: the prior artifact is not the source of truth for input identity. Require exactly 1,873 unique pairs and 281,216 effective tokens, lexical padding 472,411/global 282,032.

Use ORT 1.21.0, numpy 2.2.6, tokenizers 0.21.1, CPU 2 intra/1 inter, 256 cap, only-first truncation, pad1, batch8. Fresh processes in order FP32 global1, W4 lexical1, W4 global1, W4 global2, W4 lexical2, FP32 global2. Cap each process at 600s and 3 GiB RSS sampled inside the loop; retain partial output on cap failure. Report complete end-to-end worker wall, model file bytes, RSS, padding, load and inference time; setup/download, previous retrieval and build are separately recorded, no power or money claims.

Gates:
1. Full W4 cross-order and repeat max absolute logit difference <=1e-4 and zero stance/gate decision flips; FP32 repeat also qualifies this same bound.
2. W4 global padding <=75% of lexical and wall <=80% of lexical in both matched repeats.
3. W4 global vs FP32 global: >=90% exact stance+gate agreement in both repeats; W4 known-source top3 accuracy no more than 2 percentage points below FP32, strict accepted count and end-to-end gated complete claim count no lower than FP32. Report precision and uncited proposals separately, no authorization claim.
4. W4 <=60% FP32 file size and W4 global total wall <= FP32 global in both bracketed repeats (not historical timing).
5. Independent reconstruction, all dispatch and outcome receipts, six rejected deliberate corruptions.

No threshold changes after target outcomes. If failed, retain negative result; file savings alone do not establish an efficiency win. Compare selective accepted outcomes per worker time and peak RSS descriptively. Report all attempted runs, not just fastest. No inference on fresh examples or broad knowledge/safety claim.
