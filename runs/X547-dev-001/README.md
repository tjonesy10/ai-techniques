# X547: conversational source shortlist

[Protocol](../../docs/dialogue-source-shortlists.md) frozen at
`b092c266142a252bd150e14f51fd6f1775bd09a4` before scoring.
QuAC train v0.2 pinned as X546; 120 distinct previously unscored normalized
page titles, excluding all 24 X546 titles. This is selected development
data, not a pristine held-out model evaluation. All 938 turns: 804 exact
positive spans (115 first, 689 later), 134 no-answer, no unsupported.
No answer text or annotation fields are available to the rankers.

| Ranker | Later exact span covered | Novel later covered | Repeat later covered | Per-arm CPU (s) |
|---|---:|---:|---:|---:|
| Current question BM25 | 363/689 (52.69%) | 359/682 | 4/7 | 0.0642 |
| Pooled preceding two questions | 356/689 (51.67%) | 352/682 | 4/7 | 0.0840 |
| Current + prior reciprocal rank | 359/689 (52.10%) | 354/682 | 5/7 | 0.0830 |
| Recurrent position anchor | 362/689 (52.54%) | 358/682 | 4/7 | 0.0960 |

All first-turn arms cover 75/115. Full source contains all 804 positives.
Equal read allocation: 1,080,576 Unicode characters per arm
(three 384-character slices per turn, overlap charged). The result's
historical field name `bytes` counts characters, not UTF-8 bytes;
interpret the frozen character budget literally, not a byte budget.
No tokenizer, model inference, answer extraction or authorization.
No-answer cases are not claims of correct abstention.

All six integrity gates passed: 3,216 exact positive coverage checks
against enumerated character membership, identical reverse counts and
digest, parent replay CPU .473/.527s. Shared file selection/setup CPU
1.234s; per-arm timing includes index construction and shortlist ranking
but not downstream answer generation/scoring. Anchor vs strongest current
paired page bootstrap 95% interval [-3.00,+2.62] percentage points,
point difference -0.15pp; cost per covered later span 1.50x current
(forward), ~1.24x reverse. Frozen adoption gate failed. Prior question
position did not improve coverage at this budget. Retain simple
current-question baseline; missing span coverage is a real limitation.

**Next:** actual compact reader or Dory acquisition on a different
document cohort under broad-source versus bounded source budget; do not
tune ranks on X547 or treat source coverage as answer correctness.
Test extraction against exact publisher coordinates, measure model CPU
and accepted results, retain explicit unresolved state. X546 receipt
contracts still require independent semantic approval.

## Reproduce

```sh
curl -fL https://s3.amazonaws.com/my89public/quac/train_v0.2.json -o /tmp/quac-train.json
timeout 420 python3 -m tools.x547_dialogue_shortlists /tmp/quac-train.json /tmp/x547-result.json
python3 -m unittest tests.test_x547_dialogue_shortlists -v
```

[Machine-readable outcome](result.json).

Publication checks: 628 tests (627 passed, one skipped); 4,633 ledger
records, 61 pinned datasets; preregistration, generated findings/frontier/site,
Markdown links and whitespace checks passed.
