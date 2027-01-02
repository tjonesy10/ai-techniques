# X681: raw crowd labels on exact eQASC chains

The [frozen protocol](../../docs/eqasc-crowd-audit.md) passed.
Two pinned author archive replays matched byte for byte. Four exact
gold-chain records (three distinct questions) contain raw aggregate
`yes` labels, independently of the reader's unconditional gold-positive
branch. Three are forward fact order; one reverses the same question's
facts. All three question-level judgments agree with the frozen X677
supported category. The duplicate is not a fourth independent question.

| Outcome | Records | Distinct questions |
|---|---:|---:|
| Support | 4 | 3 |
| Rejection | 0 | 0 |
| Other/missing/mixed | 0 | 0 |
| No exact retrieved chain | 0 | 9 |

Only 25% of the original 12-question cohort has any matching annotation.
All matched questions were already supported, so this cannot validate
the seven holds or measure false positives in the bridge adjudicator.
The aggregate field is not three independently inspected votes, and
crowd judgments are not formal entailment proofs. Source licenses
for annotation redistribution remain unverified; no source text or
worker metadata is included. No reserve content, training/test archive,
model forwards or operational release.

Reproduce offline:
```sh
python -m tools.x681_eqasc_crowd ../qasc ../sciq runs/X676-dev-001/manifest.json runs/X678-dev-001/score.json runs/X680-dev-001/audit.json ../eqasc/dev-1.json ../eqasc/dev-2.json /tmp/x681.json
python -m unittest tests.test_x681_eqasc_crowd tests.test_x679_eqasc_source -q
```

Two exact replays: 14.353339 CPU seconds, 12.906318 wall seconds,
401688 KiB peak child RSS, excluding prior source acquisition and review.
Next freeze a separate eQASC candidate-chain test with actual positive
and negative judgments, excluding all QASC components already touched.
Select input identities without observing labels and score independently;
do not adjust bridge logic using these three positive examples.
