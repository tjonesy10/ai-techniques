# X85: adversarial replication of X61 WikiSQL typed slots

Frozen before rerunning X61.

## Original claim

Learned selectors 2846/4000 exact logical versus lexical 2561/4000. Frozen confidence gate missed the 90% test accuracy target (1638/1854 = 88.35%).

## Attacks

1. Check pinned parquet SHA-256 values.
2. Recheck table-identity disjointness between sampled test tables and all train/validation tables.
3. Refit on the same eligible train/dev slices, freeze the model hash, then score test.
4. Repeat at seeds 61, 62, 63, 64 and 65.
5. Compare learned slots against the lexical rule baseline and the frozen gate.

## Success threshold

`replicated` only if learned and lexical logical counts and gate accepted/correct counts match the original report. Timing may differ. A remaining learned-over-lexical gain with different counts is `partially`. Loss of that gain is `failed`.
