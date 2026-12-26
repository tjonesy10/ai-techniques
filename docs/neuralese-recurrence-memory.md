# Neuralese recurrence and memory

Status: research track; no local neural recurrence experiment yet. Here “neuralese” means internal continuous vector representations, not a claim of internal language or trustworthy memory. Distinguish (1) repeated hidden-state refinement within an answer, (2) recurrent learned working memory across segments, (3) external durable exact memory. [Looped transformers](looped-transformers.md) overlap with (1) but weight sharing at depth is not itself recurrence across history.

## Evidence and questions

- [Coconut](https://arxiv.org/abs/2412.06769v4): feed the previous hidden state back as the next input; author reports GSM8K 34.1% versus explicit CoT 42.9% and no-CoT 16.5%. A100 batch-1 latency differs at unequal quality.
- [Recurrent Memory Transformer](https://arxiv.org/abs/2207.06881v2): carry learned memory vectors across segments. Controlled equation and language-model results do not establish exact recall or durable retention.
- [Representation collapse](https://arxiv.org/abs/2612.06444v1) and [latent continuity controls](https://arxiv.org/abs/2612.26220v1): a latent channel may contribute little or collapse; auxiliary supervision or a fixed prefix may explain gains. Do not count hidden-state activity as proof of reasoning.
- [Hybrid CLS-v2 review](hybrid-cls-v2-review.md): fixed register size does not imply low total memory or correct retrieval; audit fallback and cache freshness.

## Proposed proving ground

Freeze two small benign exact-checkable task mixes: arithmetic with varying chain lengths; event streams with repeated updates, delayed questions, retractions and decoys. Compare explicit discrete scratchpad, no recurrence, matched pause/fixed vectors, shuffled or replaced latent vectors, learned recurrence, recurrent segment memory, and exact indexed memory plus a small model. Hold model/data/step budgets comparable; report parameter count, actual forward passes, memory, training cost, wall time, task quality and abstention separately. Test whether perturbations change performance and whether latent state helps beyond added compute. Test held-out lengths and distributions; compare exact retrieval and revision independently. A fixed-size vector cannot promise lossless arbitrary history: retain authorized exact events outside the model. Recurrent states remain untrusted proposals; any state-changing action requires independent current evidence and permission. No power inference.

- [Fast-weight memory evidence](fast-weight-memory-evidence.md): query-conditioned and query-agnostic fast weights, causal update-on/off controls, external learned writers, selective delta consolidation, and revision/rollback capacity limits.
