# X547: source-only conversational retrieval at a fixed read budget

After X546, test acquisition rather than another oracle integration.
Use the same pinned QuAC train v0.2 file, SHA256
ff5cca5a2e4b4d1cb5b5ced68b9fce88394ef6d93117426d6d4baafbcc05c56a.
Exclude the 24 normalized page titles selected by X546 using its exact
selection routine. Select the first eligible paragraph (>=4 questions,
context ending in the universal sentinel, and 384–60,000 raw characters
before sentinel) per remaining normalized title, ordered by SHA256 of
the string "X547:" plus title. First 120 distinct titles; no selection
by current labels. X546 scanned annotations throughout the file, so this
is a previously unscored document-disjoint development cohort, not
pristine data or unseen model pretraining.

Use fixed overlapping 384-character windows at offsets 0,192,... and
one terminal aligned window. Three windows per question, at most 1152
raw characters before any duplicate overlap. Fewer if insufficient.
Compare four deterministic rankers:
- Current: per-document BM25 (k1=1.2,b=.75) using unique Unicode
  alphanumeric lowercased question tokens, excluding the fixed stoplist.
- Pooled: same BM25 over current and preceding two questions.
- RRF: current and preceding question ranks, reciprocal rank sum with
  constant 10, previous weight .5.
- Anchor: current normalized BM25 plus .35 times pooled normalized
  BM25, plus .25 times spatial proximity to previous current-only top
  window (1/(1+distance in stride units)). First turn all current.
  Ties by earliest coordinate. No historical answer text, gold positions,
  labels, no-answer flag, model, trained parameters or threshold search.

Run every turn, construct all candidate windows from source/questions
only before any answer scoring for that paragraph. Score later turns
primarily: full exact publisher positive span contained in union of
selected source windows (not answer generation). Report first-turn,
later-turn, and later positive repeats of prior exact text separately.
A repeated answer is a diagnostic only, never an input. Verify each
original/alternative annotation matches exactly and has one positive
coordinate, exclude unsupported; no-answer is reported separately, not
scored as retrieval failure/success. Report the full-source upper bound
and interval coverage independently by enumerated character membership.
No snippets or raw labels in published artifacts.

Six integrity gates: 120 unique titles and zero X546 title overlap;
every arm has same number of windows and raw read bytes <=1152 per turn;
all source slices valid and exact checked annotations; every primary
score agrees with independent character membership; first-turn arms
identical and no answer fields consumed by proposer; reverse page-order
replay exact counts and digest, each <=180s. Report CPU per arm including
window tokenization/index, rank and selection; shared setup separately
and replicated index cost included for each arm. Parent CPU and wall
include scoring for whole replay, no real QA or authority claim.

Separate adoption gate for optional source-shortlisting only: anchor
improves later-turn positive full-span coverage by >=5 absolute points
over both pooled and RRF, and over current; anchor CPU per covered
later positive <=1.25x best baseline achieving at least 90% of anchor's
coverage (if none, compare strongest baseline). Paired page bootstrap
2000 draws seed 547, 2.5/97.5 percentiles for difference versus strongest
coverage baseline; lower bound >0. No model or autonomously accepted
answer claim. If not passed, retain strongest simple baseline and
investigate actual reader on a different cohort, not rank tuning here.
