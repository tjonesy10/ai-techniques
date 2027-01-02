# X667: natural-coverage literal routing transfer

**The unconditional release gate fails.** The identical rule that preserved
all 12 X664/X666 decisions wrongly releases four answers in a fresh
source-disjoint diagnostic population. No model was called.

| Diagnostic baseline | Correct releases | Wrong releases | Holds |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 786 |
| Unique literal option | 645 | 4 | 137 |

The rule covers 649/786 (82.57%), of which 645/649 (99.38%) are correct.
Two wrong matches are single-token and two multi-token. The raw coverage
cannot be interpreted as a safe release rate, nor can these four errors
be repaired by banning only single words. The population is a restricted
source-support task, not a representative real deployment sample.

The original pinned 1,000 rows admit 834 distinct source pairs after
153 invalid rows, 12 development overlaps, and one duplicate. Roster
selection uses no correct-option identity; first 48 by canonical hash
are reserved for the next actual model comparison (42 unique literal,
six other), remaining 786 are diagnostic. No reserved label comparisons,
predictions from a model or published source texts. Same-source question
and support disjointness is checked by normalized hashes, not semantic
near-duplicate or pretraining contamination screening.

All integrity conditions passed: bytes/shape, original X664 reconstruction,
cohort size, no repeated normalized question or support across cohorts,
exact frozen roster replay, and a separately coded sliding token-sequence
recount with identical counts. This is same-author algorithmic verification,
not an independent human reviewer. Six focused regressions pass.
Preparation took 1.993 CPU s / 1.145 wall s, evaluation plus recount
1.754 CPU s / 0.933 wall s; download time unmeasured. No energy,
model inference, external effects, or operating-cost adoption claim.

Reproduce using `python -m tools.x667_sciq_transfer prepare SOURCE MANIFEST PREPARE`
then `python -m tools.x667_sciq_transfer score SOURCE MANIFEST SCORE` with
the pinned source in [protocol](../../docs/sciq-route-transfer.md).
`python -m unittest tests.test_x667_sciq_transfer -v` exercises the
selection and match boundaries.

**Next:** on the 48 frozen rows, compare direct one-loop Dory with the
unchanged literal-first rule as a descriptive diagnostic. Do not permit
unconditional release; use the model and literal as proposals requiring
independent answer/evidence acceptance. Freeze actual predictions before
grading any reserved row. Report coverage, false release, correct recovery,
and complete process costs; do not tune the literal rule on these rows.
