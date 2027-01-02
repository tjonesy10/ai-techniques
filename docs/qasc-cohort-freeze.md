# X672: label-blind QASC evaluation cohorts

Reuse X671's exact admission policy and pinned QASC/SciQ bytes.
Independently reconstruct the eligible validation IDs and require
the X671 count (756) and SHA-256 identity. Never read answerKey,
combinedfact or formatted_question; test remains question-only.
A connected component links any two eligible validation rows sharing
a normalized question or either individual fact, in any field/order.
Compute transitive closure before choosing rows.

Sort components by SHA-256 of their sorted publisher IDs (tie by
sorted IDs); within each select the lowest SHA-256 of full canonical
label-free input (tie by publisher ID). First 12 distinct components
yield 12 qualification rows; next 48 yield 48 untouched reserve rows.
All other rows unused. No replacements or choice-based selection.
Record component membership digest, group count, sizes, selected IDs
and hashes, and qualification/reserve overlap (must be zero).
Do not expose reserve texts or answers to candidate development.

Canonical option order: sort eight strings by (X671 norm, original
string), with reverse-order second view. Four frozen evidence conditions:
both annotated facts in original order, only fact1, only fact2, no facts.
These are oracle-evidence interventions, not evidence retrieval, and
answer correctness without facts is possible through parametric recall.
Record exact prompt SHA-256 for both views and all conditions, and the
label-independent unique contiguous literal option index for the full
two-fact evidence, with ties/absence as HOLD. No labels or model scores.
Future study will choose and register its own inference arms and
budgets before executing, and keep reserve ungraded until separately
authorized by protocol.

Gate: exactly 12 qualification and 48 reserve rows from disjoint
components, no shared normalized keys within or across selected
rows, exact X671 eligible ID digest, all 480 prompt digests unique,
identical replay, alternate graph traversal partition agrees.
Synthetic tests for transitive grouping, swapped fields, order
invariance, no crossing, malformed receipt and literal boundaries.
CPU <=90 s and wall <=120 s per run, zero paid compute or power.
Failure is HOLD, not a reranking opportunity. No operational release.
