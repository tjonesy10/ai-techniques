# X84: adversarial replication of X53 AG News cascade

Frozen before rerunning X53.

## Original claim

Primary gate selected threshold 0, so the cascade used only the cheap model. Clean cheap 6782/7598 versus rich 6813/7598. Secondary clean cascade matched rich 6813/7598 with 3603 rich calls.

## Attacks

1. Check pinned train/test parquet SHA-256 values.
2. Recount exact normalized train/dev/test overlap.
3. Refit with the frozen hash split and seed 53, freeze thresholds on development only, then score test.
4. Repeat the fit at seeds 53, 54, 55, 56 and 57.
5. Compare cascade against cheap-all, rich-all and the matched random escalation baseline already in the protocol.

## Success threshold

`replicated` only if primary and secondary integer correct counts and rich-call counts match `runs/X53-heldout-001/metrics.json` and `secondary_metrics.json`. Timing may differ. If integer quality counts match but a leakage check fails, verdict is `failed`. If quality counts differ, verdict is `partially` or `failed` according to whether the original pass/fail pattern on the registered 0.5 point / 30% call-avoidance rule still holds.
