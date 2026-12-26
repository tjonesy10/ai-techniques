# X278: real table queries, blind candidate generation and acceptance

Extend X277's synthetic diagnostic to pinned WikiSQL test parquet revision
6710d0435e1f8a8b16ecaef991ab6b3dc6108f76, SHA-256
a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e.
This is a new **model** evaluation, not a previously unseen laboratory
dataset: X61–63 examined the historical WikiSQL test distribution. No new
training or tuning on these results. Select sixteen rows (eight no condition,
eight single grounded equality), by fixed SHA-256 salt x278-table-16-v1:
plus row index, distinct tables across both strata. Use X61 parser only
for scope and normalized schema/cell grounding; gold slots for labels and
stratum only. Exclude rows whose full prompt exceeds 1,100 UTF-8 bytes,
a conservative context-budget proxy (actual runtime token limit is enforced
at 512). No selection on correctness or candidate recall. Record exclusions.
Gold SQL is never executed directly as free-form code.

Generate three distinct legal typed candidates from existing lexical rule
and its slot alternatives, without the gold. Candidate 1 is existing rule
prediction if legal. Candidate 2 varies selected column in descending
existing lexical feature rank, candidate 3 varies condition in descending
existing rule rank including no condition. If either variation unavailable
fill with deterministic alternatives in order: NONE, COUNT, MAX, MIN, SUM,
AVG aggregation; then all legal selection/condition combinations. Reject
SUM/AVG over text. No outcome selection or gold injection. Fourth option
NONE_MATCHES indicates no adequate candidate. Compare candidate recall,
lexical baseline, both frozen models restricted and raw A-D, and uniform
candidate-choice expected count (one-quarter chance of correct decision
when one matching query or NONE_MATCHES exists). Each case shown with
fixed seeded random shuffle and reversed order. Use only question,
column headers/types, candidate descriptions, not source answers.
Model choice of NONE_MATCHES is correct only if the gold typed query is
absent. Evaluate accepted exact semantic query separately from exact
decision including correct rejection. Compare wrong releases,
false execution-value matches, missing-candidate rejection, unnecessary
rejection, both-order agreement, token and CPU costs. An exact executor is
not a semantic verifier. No side effects.

Gate: at least two additional **both-order exact released queries** vs
lexical rule, no increase in wrong releases across both orders, and
>=12/16 both-order exact decisions. All 32 forwards per backend complete,
900s timeout, no retries; no paid compute, training or power. If a backend
fails to complete, preserve available results and mark incomplete. Correct
answers per CPU second, process RSS and times are cost diagnostics, not
a cross-hardware comparison.

Independent SQLite parameter binding for all typed candidates and gold,
with equality matches, normalized values and order-independent result
hash; reconstruct selection, candidate lists and prompt hashes separately
from persisted manifest. Five deliberate controls (wrong column, operator,
condition, invalid typed aggregate, and altered prompt) must be detected
by logical/format or hash checks. Source text and cell contents not committed;
only row indices, slot indices, hashes and bounded model outputs,
with locally reconstructible prompts. Evaluation reports source limitations
and possible pretraining leakage. Run:
`python -m tools.x278_wikisql_probe --source /tmp/wikisql-pinned/test.parquet --workspace /path/to/models --output /tmp/x278`
then `python -m tools.x278_wikisql_audit --source /tmp/wikisql-pinned/test.parquet --output /tmp/x278`.
