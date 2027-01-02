# X675: frozen QASC reserve transfer

Replicate X674 without changing model, prompt, scoring, conditions, or
order agreement. Original X672 manifest and X673 strict re-admission;
only the 48 preselected reserve representatives, disjoint from the 12
qualification representatives by normalized question/fact component.
Two conditions (both facts, none), two orders, two loop depths,
192 forwards per depth, 384 total. All labels read only after durable
prediction commit; 48 answerKey values via preselected IDs. No raw
source text in the repository. No combinedfact, no external retrieval,
no training. Check checkpoint and runtime identity as in X674.

Scaled X674 gates: at least 40/48 both-facts correct, zero wrong,
at least eight more correct than question-only, no lost correct and
no added wrong. Compare hold-all and unchanged literal-only
proposal, show exact paired transitions. Prefer two loops only if
the second loop qualifies, adds correct without adding wrong, and
shared-preparation plus process CPU per correct both-facts result
is no greater than one loop. No threshold/prompt changes after this
registration. No operational release: answer-conditioned evidence is
not a proof of compositional reasoning or independent retrieval. No
model-pretraining disjointness claim; selected components not a random
sample. Same-author separate recount and exact score replay.
Measure both condition costs together, full process CPU/wall/RSS,
including load; record shared dependency/source restore separately.
No power inference. Budget: 1200 setup wall, 1200 wall/7200 CPU per
depth. Fail closed on missing input, invalid receipt, timeouts or
incomplete coverage; preserve partial runs, no retries after inference.
