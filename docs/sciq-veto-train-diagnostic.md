# X670: large diagnostic transfer of the unchanged X669 veto

X669 validation contained no false literal proposals, so it could not
test error detection. Use the complete public SciQ training file from
revision 2c94ad3e1aafab77146f384e23536f97a4849815, publisher LFS SHA-256
19644360954006d06e9ad3df07bddb34f8535c081b831d48f604603c713ac167,
3993099 bytes, 11679 rows:
https://huggingface.co/datasets/allenai/sciq/resolve/2c94ad3e1aafab77146f384e23536f97a4849815/data/train-00000-of-00001.parquet

This is a **rule diagnostic**, not a clean model-pretraining holdout.
Exclude any normalized question or support from the full pinned test and
validation files (see [X669](sciq-structural-veto.md)), unchanged X664
input validity filters, and duplicate questions or supports in ascending
canonical content hash. Score all remaining train rows, no subsampling.
Do not compare reserve labels from test or validation. X669 guard
implementation unchanged (SHA-256 866350910c886f82565c1016e205cc3d099f87bac139b6e4024d1911b683fcc6).
Freeze compact row IDs, all five predicted choices, ordered content hash,
and exclusion counts before label comparison; no source texts in receipts.

Primary gate: combined zero wrong, >=70% and >=20 baseline correct
proposals retained, and >=5 baseline wrong proposals exposed. Report
all arms and vetoed correct/wrong by guard; no new tuning or model runs.
Five paired timing repeats on cached diagnostic fields, exact timed
output match; separately coded sequence-match/recount for every row.
Same author, not independent reviewer. Report preparation and grading
CPU separately. Budget 90 CPU seconds and 120 wall seconds per stage,
no paid compute or retries after outcome. If fewer than five errors,
inconclusive; if residual error, reject. No operational release even
if gate passes. Preserve test and validation reserve untouched.
