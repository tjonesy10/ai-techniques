# X660 — independently compare frozen blind decisions to publisher targets

Use only the twelve fixed X658 inputs and the X659 frozen decisions. Verify
source bytes and all selected input hashes again; require exact ordered
identity with the blind manifest. Verify every cited sentence hash using
the original sentence splitter. A candidate is aligned only if its entire
normalized hash set equals the publisher target hash set (casefold and
whitespace only). Record intersections, exact equality, holds and
mismatches; never change or replace a prior decision. A hold is not a
publisher answer. Audit offsets separately: "from" must be an array
matching targets in length, each start a nonnegative integer; compare the
literal context slice at the declared start with each literal target.
Classify missing, malformed, exact or mismatch; no offset repair or
alternative search. Report hashes/counts, not source text. No reserve
labels are inspected or reported. No model inference. Success: twelve
bound decisions, all support hashes match, complete classification, exact
replay and four regressions. Only an exact set match with verified support
is provisionally eligible for the next prompt budget audit. Offset
failure is reported separately and prohibits claiming verified offsets.
Budget 120 CPU seconds per replay.
