# X292: learn a source-grounded memory mutation without a supplied span

X291 supplies oracle service, intent, span, and four candidate fields. This next
test removes the last two, preserving known service/intent to isolate the text
bridge. The proposal engine must choose both exact character offsets and the
schema field, or hold. An exact span receipt establishes what was said, not
whether it refers to that field or authorizes an update.

## Frozen source and scope

Original Google Schema-Guided Dialogue, publisher pin
`e852981ae34990f4358979625854259302feaa78`, CC BY-SA 4.0. Train files
001, 002, 010, 020, 030, 040, 050, 060, 070, 080 selected at fixed intervals
for domain breadth; split by SHA256("x292-split:"+dialogue ID) modulo 5
(0 calibration, otherwise train). Test 004–006 (disjoint from X291 001–003).
Source SHA256 for every file pinned in implementation. No test model scoring
before registration; service distributions inspected only for feasibility.
No source utterances, values, learned vocabulary or learned model published.

Every noninitial USER turn with exactly one frame, active schema intent, and
at least one noncategorical required/optional slot enters the census.
Gold is either one exact (slot,start,end) mutation when state changes in
exactly one field, with no removed fields, exactly one annotated span that
agrees with changed slot and literal state value, and a noncategorical slot
in the known intent; otherwise HOLD (no single supported mutation by this
contract, not an assertion of unchanged state). Report unchanged and
unsupported-changing strata separately. No gold injection into the search.
Previous state is used by the evaluator only. Candidate inputs are user
utterance, preceding assistant utterance, schema service/intent and fields.
No end-to-end intent discovery, state execution, or model calls.

## Models and comparisons

A word-bound span enumerator generates substrings spanning 1–8
Unicode word runs in the current utterance (including inter-word punctuation).
If >60 word runs, no candidates; count all such cases. Train a sparse
logistic span scorer (FeatureHasher 2^16, binary labels, deterministic
liblinear C=1, balanced classes). Include gold if enumerable and up to
12 hashed negative spans per training turn, fixed key "x292-span-negative:".
Features: length, position, casing, digit/punctuation shape, boundary
context, localized tokens, previous assistant lexical cues. Do not feed
source offsets, slot annotations or gold intent beyond supplied known intent
to scoring except supervised labels. For the slot scorer, train on gold
enumerable span and up to two hash-selected negative spans per turn against
every candidate noncategorical slot. Include non-gold/unsupported turns as
negative. Shared span and schema-context features, lexical overlap, span
shape × field words, assistant and current word cues × field words;
2^16 features, same logistic config. Gold inclusion is training-only.
Predict top three spans across the full generated pool.

Compare (1) lexical field selection using first span and max cue overlap,
(2) learned field selection for first span, (3) joint max of sum of span
logit and learned slot logit among three spans and all schema fields.
Stable ties by numerical character offsets and field name. For lexical
policy confidence = top span logit + lexical overlap difference between top
and second field (zero if tied), not a calibrated probability. For
factorized/joint confidence = chosen span logit + chosen learned slot logit.
No-span/no-field produces HOLD. For each policy report ungated top proposal
accuracy and source-span coverage; on calibration select lowest score
threshold among unique score values and +infinity yielding at least 20
released and >=95% exact precision (otherwise always hold). Thresholds fixed
before held-out scoring. Include the default lexical comparison with same
learned span scorer (so this is a conditional field-selection comparison,
not a stand-alone rule baseline).

## Primary gates

On all test cases, joint learned calibrated policy must have >=95% precision,
>=20 released, >=40% recall of supported mutations, and >=5 percentage points
more recall than best of calibrated alternatives while not lowering precision.
Ungated joint must improve exact mutation accuracy on supported cases by >=5
percentage points over learned factorized. Report all gates including failure.
Include supported gold enumerable count, top3 span recall, per-service results,
same-source vs unseen service, accepted/correct/wrong/hold, errors by stratum,
training CPU/wall, candidate evaluation CPU and counts, serialized model bytes
and peak process RSS (whole experiment, not model-inference-only). No power or
paid compute; stop on source mismatch or >10 minutes for one execution.

Independent audit independently joins source turn history, reconstructs gold
and candidate spans/slots, checks all released/evaluated receipts and fixed
calibration threshold selection, and rejects changed source, label, offsets,
slot, threshold and receipt cardinality. Deterministic repeat of selected
score/decision receipts before promoting an empirical result. Source text
and individual literal values remain local. This does not verify actual
authority, correctness of source annotations, or robust open-world extraction.
