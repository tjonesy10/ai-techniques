# X659 — TimeQA blind evidence and span audit

Keep all twelve X658 items in their fixed order, no replacements. Verify
both byte identities and every selected ID, normalized document and question
hash before reading questions. Publisher BigBird/main.py at the pinned
revision treats targets as answer strings and uses "from" as character
starts for training, but ignores starts in evaluation. First export ONLY
selected questions and contexts locally with no target fields. Conduct a
blind reading: identify exact answer spans and the dated clauses supporting
the requested interval; if the requested time or role is underspecified,
contradicted, or no explicit evidence supports an answer, hold instead.
Record candidate hashes, support line numbers and reasons, not source prose.
Freeze the blind decisions before comparing any target. This is a single
reviewer, not independent human adjudication. In a subsequent run compare
exact normalized target sets (casefold and whitespace normalization only),
and separately audit the publisher offsets; retain mismatches and holds.
Never tune or replace based on publisher targets. No model scores, no
reserve target interpretation. Four synthetic cases exercise source-bound
selection, mismatch rejection, target exclusion and deterministic projection.
Budget 120 CPU seconds per extraction. Output only hash manifests and
aggregate evidence; the source texts stay local. Success for this first
stage is all twelve source-bound inputs and complete blind decision
manifest (including holds); label alignment and prompt token budget are
separate gates.
