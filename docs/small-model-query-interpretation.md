# X277: language to typed memory query, clarification and execution

A new synthetic development diagnostic of the semantic bottleneck identified in
X276. A deterministic executor can be correct given the right query; selecting
a well-typed but semantically wrong query remains unsafe. No external actions.

Twelve manually authored requests (eight determinate, four under-specified)
with one shared artificial ledger are frozen in benchmarks/x277/cases.json.
Each query specifies key(s), effective day and receipt cutoff; no inference
default is permitted for missing fields. The correct choice is a typed query
or CLARIFY. Each case has three other plausible choices. Two presentations:
fixed seeded option permutation, and reverse of that permutation. All options
are structurally valid; clarification is not execution. Distinct queries can
produce the same value. Report exact query match, exact both-order cases,
unnecessary clarifications, unsafe execution proposals on missing-field
requests, and wrong-query/same-value counts. A syntax-only gate cannot catch
semantic mistakes. A gold-label gate is offline analysis, not a deployable
verifier.

Baseline: fixed conservative lexical rule that recognizes named ledger keys,
literal day/receipt phrases and explicitly requests clarification if fields
are missing or conflicting; accepts only one candidate matching its extracted
fields. No synonyms inferred, no post-result tuning; rule uses only request
and options. A clarifying rule may abstain on determinate requests. Treat
this as abstention, not as correctness. Both existing pinned CPU models run
one raw token and restricted A-D, no training, 512 context, six threads. All
24 model forwards per backend count, no retries, 900s ceiling/backend.
Measure total process resources, per-case CPU/time/tokens, paired model
agreement and invariance. Model improvement gate: both-order exact >=9/12,
zero execution proposals on four ambiguous items in both orders, and at least
two more both-order exact cases than deterministic baseline. Compare costs,
not directly to a different task in X276. Failing any gate means do not deploy
the candidate route autonomously. Do not claim general reliability.

Independent SQLite implementation computes results for every non-clarification
candidate and compares with exact Python execution; reconstruct permutations,
hash prompts, match keys and score receipts. Include wrong cutoffs, same-value
different query, missing field and retraction controls. Run on local CPU:
`python -m tools.x277_query_probe --workspace /path/to/models --output /tmp/x277`
then `python -m tools.x277_query_audit --output /tmp/x277`.
