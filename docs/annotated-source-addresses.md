# X543: publisher-annotated source addresses

Move from ConvFinQA's value-derived operand matching to independently authored
precise source-coordinate annotations in the pinned TAT-QA released gold test
(277 documents, 1,663 questions, already used at row/paragraph level in X173).
This is new address-level evaluation on a previously used public split, not
pristine holdout and not independently adjudicated truth. No retraining or
question/answer text redistribution. Original paper's mappings may be incomplete.

Use existing X539 strict numeric address and source bounds (table row and column
both nonzero, exact complete prose-number span, magnitude <=1e9).
Enumerate candidates from document alone; record coverage of all mapping
addresses and hold malformed, empty or partially unsupported sets separately.
Check exact candidates and numeric values with separate traversal/Decimal
parser; reconstruct each candidate via the existing source-bound materializer.
Compare all eligible questions using flat BM25 row+header or entire paragraph
versus source-local role score (IDF-weighted question-token coverage normalized
by square root of distinct role tokens; row header, column header, cell surface
or ±12 words of a prose span). Rank the same bank and select top 1 and 5, stable
lexical address tie break. No answer, mapping, modality, derivation, facts or
target labels in candidate formation or ranking. Only after ranking compare
with exact annotated coordinates. Count complete mapped coverage and micro hit
counts, selected candidates, and cases where the same values appear in the
selected set without exact mapped coverage. Construct one equal-value
unannotated substitution per gold coordinate with an alternate. This is an
annotation-based falsification of value-only verification, not proof that the
alternate is semantically false in all contexts. No actual model.
Forward and reverse replay, no changes or threshold tuning after scoring.

Six integrity gates: 277 documents and 1663 questions; zero independent scan
disagreement; all enumerated materializations match numeric values, >=100
eligible questions; nonzero equal-value distractors and at least one control
per such question; identical digest, metrics and counters on reverse replay;
each replay <=180 seconds. Separate proposal gate: local@5 complete coverage
at least 3 percentage points higher than flat@5. Report combined CPU/wall,
not isolated ranking cost or energy; this is not an authorization gate.
Exact address qualification from the publisher is not evidence that arbitrary
natural-language questions can be resolved automatically. Next choose a new
external document cohort and bind exact approved addresses to durable execution
with equal-value substitution and same-value revision controls.
