# X48: actual masked-diffusion commitment schedules

Preregistered at c58138ab9f89e50a0890ecaa7f856e14536f1d74. Same pinned 169.6M MDLM CPU checkpoint, 12 authored sentences and four fixed masked positions each. Every method must fill the same four tokens; deterministic greedy policies, not paper's ancestral sampling. 

| Schedule | Exact tokens / 48 | Exact sentences / 12 | Actual forwards | Sum forward + scoring seconds | Seconds / correct token |
|---|---:|---:|---:|---:|---:|
| All four at once | 22 | 1 | 12 | 0.852 | 0.0387 |
| Confidence-ranked two | 21 | 1 | 24 | 1.755 | 0.0836 |
| Leftmost one | 21 | 1 | 48 | 3.403 | 0.1620 |
| Confidence-ranked one | 21 | 1 | 48 | 3.474 | 0.1654 |

One-shot parallel is the best measured cost and matched count here, 75.5% less forward+scoring elapsed than confidence-one, 75% fewer forwards; both have one exact sentence. Confidence-two beats parallel on one task, loses two; left-one loses one, wins none; confidence-one wins two, loses three. All policies get 9/24 fact tokens; none reconstructs a complete fact sentence. Ordinary group parallel 13/24, other three 12/24, one exact each. More rounds do not improve this selected diagnostic; all accuracy is low, exact target is sometimes ambiguous, no semantic or instruction following conclusion.

48 trace receipts, 132 real full forwards. Verifier independently reconstructs token IDs from pinned tokenizer and authored targets, each schedule's commits, visible token preservation, paired scores, timing totals, and rejects 6/6 corrupted controls. Receipts preserve proposal IDs/confidences; independent verifier does not independently execute neural logits. Runtime `calls` is policy outcomes, not model forwards, as reported in metrics. Setup 1.789s, peak process RSS 1,662,784 KiB. No measured watts, energy, network or total dollar cost. The fixed authored cases are development, not external holdout, and no AR checkpoint comparison. Next distinguish context-dependent mask completion with independently checkable answer constraints from ambiguous natural-text reconstruction; compare adaptive commitment only after a stronger quality baseline.

Reproduce using [registered protocol](../../docs/mdlm-completion-proving-ground.md).
