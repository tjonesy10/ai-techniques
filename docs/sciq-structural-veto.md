# X669: conservative structural veto for cheap evidence proposals

X667's four development-only false literal proposals arose from inflection
mismatch, written/digit number mismatch (two), and an echoed question
entity with missing target. X668's closed reserve is not used to develop
or select this rule. A veto cannot improve the underlying literal choice;
it can only decline to bypass a model.

Use the pinned publisher SciQ validation parquet, size 338503 bytes,
SHA-256 455dd9f1d725cd3ecbce369799a2fbbdbbfecf51ab84a86d56ba3370dc847b8a,
revision 2c94ad3e1aafab77146f384e23536f97a4849815:
https://huggingface.co/datasets/allenai/sciq/resolve/2c94ad3e1aafab77146f384e23536f97a4849815/data/validation-00000-of-00001.parquet
Publisher LFS identity obtained from the revision tree before download.
Check 1000 rows. Exclude empty/oversize/non-distinct-option rows under
X664 filters and any normalized question or support appearing in the
entire previously used test file, then deduplicate validation likewise
in ascending canonical content hash. Freeze first 48 as untouched model
reserve; grade every other admitted row, no selection by label.

Baseline: X664 unique exact normalized contiguous option in support.
Veto A: map number words zero through twenty and decade words (thirty
through ninety) to corresponding digit tokens; additionally strip a
single trailing s on alphabetic tokens length >3, except ss/us/is.
Require the expanded option-match set to be exactly the same singleton
as baseline. No promotion or stemming beyond this deliberately simple
normalization. Veto B: reject a singleton whose exact normalized option
is already contiguous in question. Combined: require both A and B.
Hold-all control. Compare coverage, wrong and correct proposals, holds,
veto overlap, and CPU per correct. Record five paired alternating-order baseline and
combined decision-pass timings on cached diagnostic input fields (no labels);
full process preparation and grading CPU recorded separately. Timed
outputs must exactly match the frozen manifest. No model-time estimate. These are candidate proposals, never
unconditional releases or independent semantic verification.

Primary gate: combined yields zero wrong and retains at least 70% of
baseline correct diagnostic proposals (at least 20), with at least one
baseline error available to detect. Report all arms regardless of gate.
A zero error count is not proof; no operational use; a passed gate only
nominates another actual frozen-model comparison. No tuning on diagnostic
validation or reserve labels. Freeze manifest and choices before grading;
separately coded sequence-match/recount corroborates decisions and
score (same author, not independent human review). Preserve counts and
source/roster hashes, not source text; no paid compute or power. CPU-only,
30 seconds wall/30 CPU seconds per preparation or grading invocation;
no retry after outcome, no model forwards. Development counterexamples,
known-valid and mutation checks before held-out preparation.
