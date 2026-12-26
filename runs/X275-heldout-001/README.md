# X275: Dory selective recurrent depth

[Frozen protocol](../../docs/dory-selective-depth.md), published as `88ada278e3c9a2d3383a6d0cf15aacd501a596e4` before inference. Same pinned Dory Q4_K_M checkpoint at one and four loop passes. 12 new calibration and 24 new trial OpenBookQA IDs, disjoint from 44 previous cases. All 60 actual model forwards completed. Simulate depth escalation from measured paired outcomes; not a live incremental-depth runtime.

The third-lowest shallow logit gap in calibration was 0.3460083. Without using calibration answer labels, that cutoff routes four of 24 trial questions (16.7%) to a fresh four-loop forward after the shallow computation.

| Policy | Correct /24 | Gains / regressions vs shallow | Case CPU seconds | CPU seconds / correct |
|---|---:|---:|---:|---:|
| Fixed one loop | 18 | 0 / 0 | 85.03 | 4.72 |
| Fixed four loops | 18 | 2 / 2 | 222.82 | 12.38 |
| Gap-guided cascade | 19 | 1 / 0 | 124.83 | 6.57 |

The cascade uses **44.0% less measured case CPU than fixed four loops** while getting one extra answer correct. Against the stronger cheap baseline, however, it uses 46.8% more CPU and 39.1% more CPU per correct. It gains only one answer, short of the registered two-answer threshold. Matched-count hash controls (32 seeds, four reruns each) average 18.09375 correct, with five seeds at 17, nineteen at 18 and eight at 19. The uncertainty policy beats the mean by 0.90625, short of the registered one-answer threshold. Three of six adoption gates pass: complete, <=1 regression, and deep-comparison. **Do not promote this routing threshold.** On this cohort prefer one loop when efficiency is primary.

All raw first outputs are A-D and equal their constrained choice on the 24 trials. Whole processes: one-loop (includes 12 calibration cases) 131.09 CPU seconds, 24.62 wall and 3,285,988 KiB peak RSS; four-loop 224.47 CPU seconds, 40.08 wall and 3,270,416 KiB peak RSS. Calibration costs an additional upfront 44.04 case CPU seconds/7.85 wall, excluded from trial policy comparisons but not system accounting. Serial trial case wall of shallow, deep and cascade is 15.13, 38.86 and 22.09 seconds. These hypothetical policy totals assume fresh reruns, do not credit shared intermediate state, and omit runtime switching/load overhead beyond the separately measured processes. No real cascade wall/RSS measurement or power inference. Dory setup after workspace reset succeeded through the checked-in recovery script: weight download/verification 89.59 wall seconds, runtime clone/build 68.54 seconds, tool install outside these receipts.

Independent audit checks 60 prompt hashes, all 60 label choices from four saved scores, distinct source author test labels and timing receipts; six parser/score controls, 32 deterministic matched-count comparisons. No independent model replication. The study tests an extreme quantized checkpoint with a small public cohort; no claim of general adaptive-depth utility or significance.

Next: move beyond multiple-choice scoring to actual frozen-model memory and verified tool use; compare raw event history with a compact evidence-backed current-state projection and an independent exact verifier on new tasks. Future depth research should test a reusable loop-state technique or task-specific router using a different holdout, rather than optimizing this cutoff on these results.
