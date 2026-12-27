# X341: Share feature matrices within candidate searches

[X339](../runs/X339-dev-001/README.md) matched reset accuracy with fewer candidate-row operations but 40% higher CPU. Can an exact, local reuse mechanism reduce the *actual* cost, rather than manipulating a proxy?

Use the same SHA-pinned Banking77 and CLINC OOS data and eight fixed classifier candidates as X339, but select **fresh non-overlapping normalized texts** (exclusion of all 5,120 X339 texts and all duplicates across both sources). New salt, 64 eligible labels per source, eight disjoint groups of eight labels/source. Per label: 12 train and 4 development texts from official train; 4 witness and 12 held from official test. 4,096 unique texts, 16 tasks, 15 transfer tasks (first warmup). No source text copied to repository, only frozen manifest digest, identifiers and predictions hash. Public benchmark exposure and prior label overlap possible; this is a new data block, not an unseen dataset.

Factorial comparison:
- Reset: four salt-ordered full candidates each task (all eight on warmup).
- Screen: all eight on 3 train + 1 internal validation example per label, two best then full fits (all eight full on warmup).
- Separate: every candidate independently fits its TF-IDF vectorizer and classifier.
- Shared: within an identical training/evaluation split and feature family only, fit TF-IDF once and reuse train and evaluation matrices across the LR and NB heads. No reuse across task, split, family, or normalization settings; coefficients independently fit. Independent screening and full phases. A witness is transformed only for the selected candidate if development >=21/32; release requires witness >=21/32. Hidden success >=63/96. Hidden predictions stay outside decision flow.

Freeze implementation and fixture digest before outcome collection. Five full repeats with per-task rotated arm order, require exact deterministic outcomes over repetitions. Charge candidate creation, vectorizer fit+transform, classifier fit, screening, selection, witness transform+score in per-arm process CPU; warmup separately; hidden scoring CPU separate. Count both classifier fits and vectorizer fits, aggregate constructed feature nnz (allocation proxy, not peak memory), witness rows. Exclude setup loading, initial fixture creation and external process overhead common to all; no energy claim. Report all five measured times, median transfer CPU; shared method may cost extra live matrix memory. Candidate-score, winner, witness, held prediction hash and releases must match on reset-separate vs reset-shared and screen-separate vs screen-shared.

Seven gates: exact reset equivalence; exact screen equivalence; shared screen vectorizer fits <=75% of separate screen; shared screen median transfer CPU <=80% of separate screen; shared screen median transfer CPU <=shared reset; hidden accuracy within 14 correct of reset (1% of 1,440); false releases no more than reset and good releases >=95% of reset. No claim of production safety from witness samples. Run audit independently and deliberately perturb one prediction hash to verify rejection. Compare all arms even if a gate fails.

```bash
OPENBLAS_NUM_THREADS=1 python -m tools.x341_shared_features --source /tmp/x339-data --output /tmp/x341 --prepare-only
OPENBLAS_NUM_THREADS=1 python -m tools.x341_shared_features --source /tmp/x339-data --output /tmp/x341
OPENBLAS_NUM_THREADS=1 python -m tools.x341_shared_features --source /tmp/x339-data --output /tmp/x341 --audit
```
