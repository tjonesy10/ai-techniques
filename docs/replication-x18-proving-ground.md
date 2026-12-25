# X83: adversarial replication of X18 CLINC150 routing

Frozen before rerunning X18.

## Original claim

Word+char score gate: 97.89% known selective accuracy at 83.2% coverage and 92.3% OOS recall on the pinned CLINC150 test split. Word-only score gate: 97.76% at 78.24% coverage, 92.8% OOS recall.

## Attacks

1. Re-download the pinned `data_full.json` and check SHA-256 `36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0`.
2. Confirm train/val/test index partitions are the publisher splits, with no train-test utterance overlap after case-folded whitespace normalization.
3. Recalibrate on validation only, freeze thresholds, then score test once.
4. Repeat calibration and test at seeds 42, 43, 44, 45 and 46 by changing `LinearSVC.random_state`. Seed 42 is the original seed.
5. Compare against the ungated always-classify baseline and a reject-all weak baseline.

## Success threshold

`replicated` only if seed-42 integer counts match `runs/X18-heldout-001/report.json` exactly. If counts differ but word+char still beats word-only on known coverage at the registered safety constraints, verdict is `partially`. Otherwise `failed`.

Environment for the primary rerun: Python 3.12, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, matching the original report as closely as this VM allows.
