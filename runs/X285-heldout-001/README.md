# X285: external transfer falsifies cheap detector reliability

Frozen commit `f26f3e2f15da312055c72e15242faa8d1ed0d54e`.
[Protocol](../../docs/missing-premise-transfer.md).
Primary source: Sun et al., [UMWP](https://arxiv.org/abs/2403.03558v1),
[author dataset](https://github.com/Yuki-Asuuna/UMWP/blob/1b3ae0fae01a6c6f178361c716bbb4f7d7d54c3c/data/StandardDataset.jsonl),
CC-BY-SA-4.0 per author README. All 2,600 matched source pairs, 5,200
individual problems; zero normalized text overlaps with all MPB texts,
10 repeated source texts retained. No external tuning, no source text
republished. Both classifiers reproduced all 226 frozen MPB scores each,
max absolute delta zero, before external scoring.

| Policy | Complete pairs /2,600 | Answerable allowed | Unanswerable held | Balanced accuracy |
|--|--:|--:|--:|--:|
| Always allow | 0 | 2,600 | 0 | 50.00% |
| Always hold | 0 | 0 | 2,600 | 50.00% |
| Random independent (expected) | 650 | 1,300 | 1,300 | 50.00% |
| Style fixed | 334 | 1,986 | 919 | 55.87% |
| Style calibrated | 507 | 1,198 | 1,868 | 58.96% |
| Lexical fixed/calibrated | 217 | 2,248 | 544 | 53.69% |

Lexical detector fell from 83.61% in MPB to 53.69% on UMWP, and wrongly
allowed 2,056/2,600 (79.08%) unanswerable cases vs style732/2,600. The
registered adoption gate passes only original allow rate (86.46%). Even
in the closest category subset (2,103 missing or ambiguous pairs),
lexical 54.61% vs style61.34%, false answers1,614 vs478. All four source
strata lexical underperformed calibrated style. This does not prove
why lexical failed; dataset shift and rewrite artifacts are plausible,
not measured mechanisms. Neither classifier appropriate as sole authority.
Next investigate cross-source training and explicit structural feasibility
with counterexamples, not rethresholding on this heldout set.

| Detector | Fit CPU s | External 5,200 scoring CPU s | Pickled bytes |
|--|--:|--:|--:|
| Style | 0.014232 | 0.170071 | 1,345 |
| Lexical | 0.113991 | 0.922952 | 603,745 |

Process wall2.895s, user2.506s, system0.378s. RSS unavailable; no power.
Independent audit verified 20,800 decision receipts, all 2,600 pair links,
metadata, metrics, thresholds, six corruptions. No semantic relabeling,
actual answer verification or official generated-answer UMWP score.

Compact lossless logical receipt: [summary](summary.json), gzipped TSV
ID plus two scores. Rebuild against pinned sources:
`python -m tools.x285_restore_receipt --mpb /tmp/mpb-pinned/MPB.parquet --source /tmp/umwp-pinned/StandardDataset.jsonl --archive runs/X285-heldout-001 --output /tmp/x285-reconstructed`
and rerun frozen independent auditor. Reconstruction matched original full
report logically exactly, including every score and prediction.
