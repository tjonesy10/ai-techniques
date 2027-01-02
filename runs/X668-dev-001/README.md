# X668: actual Dory on the frozen SciQ reserve

**No qualification for unconditional literal routing.** All 48 cases and
108 actual forwards completed, after the preregistration commit
`79a4e0869d0ed8ed030a71d960b27fc55b38ff2d`. Prediction receipts were
committed at `20e52f543a35e53ada6e7b572ebcd44bf1dee832` before scoring.

| Arm | Correct | Wrong | Hold |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 48 |
| Literal only | 41 | 1 | 6 |
| Actual direct Dory | 48 | 0 | 0 |
| Actual literal-first route | 47 | 1 | 0 |
| Literal/model agreement | 47 | 0 | 1 |

The route reduces total request CPU from 1252.788 to 137.771 seconds
(89.0%) and wall time from 214.654 to 24.937 seconds (88.4%), including
source reconstruction and fresh model load but excluding shared setup.
All 12 overlapping model decisions match. Direct Dory resolves the sole
incorrect literal proposal and damages none of the 41 correct literal
proposals. Conservative agreement withholds the error but requires the
full direct pass; it is not an independently verified release. No
operational release in any arm. Neither single-pair timing nor 48 cases
establish repeatable deployment performance. X667 already disqualified
the unconditional rule on its larger diagnostic cohort.

Shared rehydration: checkpoint download/verification 157.590 s wall,
runtime build 86.053 s wall, additional identity verification and
native link in link.json. No power measurement. Frozen checkpoint
Q4_K_M, six threads, one loop. Score uses source publisher answer identity;
same-author independent algorithmic recount matches each count (not an
independent reviewer or evaluator). Raw TSV preserves restricted label,
greedy output, timings and five label maxima plus log normalizer, not
full vocabulary logits. Artifacts contain row identifiers and option
indices, not dataset text.

Next: develop a separately qualified cheap structural error detector
against an entirely fresh source cohort. Do not tune on this closed
48-row panel or claim the 89% saving as a quality-preserving gain.
