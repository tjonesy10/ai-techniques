# X242: calibrating pair links versus complete scope sets

**2/6 gates passed: evidence support and independent audit.** A 219,026-byte trained scope linker improved F1 over proximity, but a threshold chosen on distinct articles failed to reach the target precision on new trial articles. A full-set release gate selected no feasible threshold.

Same official MeasEval data and frozen [X241 features](../../tools/x241_scope.py), newly fitted on 48 train articles / 4,798 candidate pairs; calibration on 15 disjoint articles / 1,603 pairs, 177 anchors. Trial: 14 articles excluded from both fit and calibration, 281 anchors, 551 positive pairs among 2,880 candidate pairs; zero excluded documents. No article overlap with this model's fitted/calibration subsets. Trial paragraphs are new to these experiments; their article identifiers appeared in earlier publisher splits, so this is not a truly independent dataset.

| Pair policy | Correct links | Wrong links | Missing | Precision | Recall | F1 | Exact anchor sets |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nearest | 419 | 323 | 132 | 56.47% | 76.04% | 64.81% | 64/281 |
| Logistic 0.5 | 394 | 112 | 157 | 77.87% | 71.51% | 74.55% | 130/281 |
| Logistic 0.9 | 274 | 30 | 277 | 90.13% | 49.73% | 64.09% | 111/281 |
| Calibration-selected 0.95 | 206 | 15 | 345 | 93.21% | 37.39% | 53.37% | 82/281 |

Calibration threshold 0.95 attained 152/159 (95.60%) correct links on calibration but not on trial. Neither precision nor recall gate passes.

| Whole-set policy | Released | Exactly correct | Wrong | Coverage | Exact precision |
|---|---:|---:|---:|---:|---:|
| Fixed confidence 0.5 | 281 | 130 | 151 | 100% | 46.26% |
| Fixed confidence 0.9 | 75 | 60 | 15 | 26.69% | 80.00% |
| Calibration-selected abstain | 0 | 0 | 0 | 0% | Undefined |

No calibration threshold satisfied both ≥95% complete-set precision and ≥20 released anchors. The best supported high threshold (0.95, 27/29 exact) missed precision; 0.99 had only six samples. Abstaining all is correctly recorded as no capability, not perfect accuracy. The confidence calculation is a heuristic, not the probability that a full set is correct.

## Reproduction and interpretation

Independent source census verified all 2,880 candidate labels and anchor inventories, all selected-pair counts and three complete-set policy counts, six corrupted receipts rejected. Repeated receipt digest identical. Source text path adapter documented separately; failure occurred before any trial TSV read, no outcome-driven change. Fit/calibration plus trial scoring took ~0.83s post-import; peak RSS 175,680 KiB. No LLM or energy measurement; source acquisition and human annotation excluded.

The architecture should represent a proposed link, a proposed **set** of links, and evidence of completeness as different objects. A pair-level score cannot be applied to the completeness of a set. Preserve an explicit unknown/needs-clarification state; do not claim that zero incorrect releases proves recall or task success. See [protocol](../../docs/measeval-calibrated-set-protocol.md), [summary](summary.json), [X241](../X241-heldout-001/README.md), [official paper](https://aclanthology.org/2021.semeval-1.38/).
