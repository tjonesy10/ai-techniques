# Depth without the weight: shared-block schedules

2027-01-02. User-shared primary [white paper](https://baselayerrobotics.com/papers/Depth_Without_the_Weight_LoopyConvNeXt.html) and [pinned author archive](https://github.com/gnulnx/BaseLayerRoboticsResearch/tree/2a6af0e933d548e4ae58218599109ee689e74ad0/papers/2027-01-depth-without-the-weight). P-loopy-convnext-depth. This is an engineering vision result, not language-model evidence.

## Source arithmetic check

Fetched the 52-row [CSV](https://raw.githubusercontent.com/gnulnx/BaseLayerRoboticsResearch/2a6af0e933d548e4ae58218599109ee689e74ad0/papers/2027-01-depth-without-the-weight/Depth_Without_the_Weight_52_Models.csv), SHA-256 `b1e4871de2bcbfe4d3e93fcda896c579d560eac9899c3feeeb9700b8db4416ee`. Recomputed mean mIoU of the three medium-width cohort2_stageB seed rows per schedule (seed suffixes 42, 43, 44); matched 18-block compute:

| Schedule | Parameters (M) | Mean test mIoU |
|---|---:|---:|
| AAAA, shared | 3.01 | 0.2312 |
| ABAB, alternating | 5.12 | 0.2345 |
| AABB, grouped | 5.12 | 0.2319 |
| Untied | 16.57 | 0.2257 |

ABAB improves mean by 0.0026 versus AABB at identical parameter/operation count, but loses on seed 43. AAAA reduces stored parameters by 81.8% relative to untied and wins on all three seeds.

Cohort 1 equal-depth, same-width CPU/GPU timings are single-author measurements. Recalculated 4-thread CPU latency reduction as 1 - shared / untied: Nano -15.5%, Small +13.6%, Medium +16.1%, Large +27.9%. Large 70.29 vs 97.46 ms at 28.3532 GMAC; GPU 9.25 vs 9.53 ms. Reuse saves memory, not arithmetic; cache locality is plausible but unprofiled. A 27-block medium ABC cycle achieves 0.2375 vs 0.2295 grouped (one seed). Very small width can lose accuracy with complete tying.

## Implication for the language track

Test phase diversity independently of parameter count and executed depth. Compare AAAA, ABAB and AABB with identical token data, width, seed and optimizer; compare untied as an additional capacity control. Use a fresh relational composition task, separate atomic fact readiness from multi-hop success, and independently grade held-out answers. Match total work or report correct answers per CPU-second, including embedding/output costs and cache traffic. Measure warm and cold execution separately across working sets; avoid attributing CPU latency differences to cache reuse without counters. Preserve the earlier Dory/Inkling composition failures as contrary evidence rather than assuming a gain from weight reuse.

This is a follow-up design lead for the existing recurrent-depth track, not a reason to train a large vision model or change the primary text evaluation. No weights, checkpoints, model training, GPU execution or power measurement attempted. The 60-frame robot transfer does not establish deployment readiness or transferable language performance.
