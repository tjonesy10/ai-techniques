# X297: scoped rolling memory on multi-service source streams

X295's strict single-service eligibility found zero eligible dialogues and
aborted before scoring. No outcomes were observed. X297 is a new
experiment, not an adjustment of a scored result. It keeps the six
projection policies, mutation proposal contract, metric and decision
gate of [X295](sgd-long-horizon-state.md) but changes the evaluation unit
from a whole single-service dialogue to a separately scoped service
observation stream in a multi-service dialogue.

Original SGD publisher e852981ae34990f4358979625854259302feaa78, CC BY-SA
4.0. Prospective structural census (only IDs, content digests, services
and user frames, not labels or scores): untouched test 019, 021 and 022,
384 dialogues and 1,079 service streams with at least two observations,
4,816 subsequent service observations; no undeclared or duplicate
service frames, zero raw ID or content digest overlap with training or
X291–X296. Source file hashes pinned. Preflight all source files and
require exact census before fitting; reject empty, duplicate or ambiguous
frames. Content digests exclude dialogue ID. No title/label-based source
selection. Use frozen original X292 training/refit and required exact
scorer hash, no new fitting on held-out labels.

For each declared service, enumerate its unique user frames in temporal
order. First observation is privileged full annotated starting state;
streams with one observation have no after-state score. Evaluate only
observed service frame at each later observation, not unobserved service
state. Do not infer that another service is unchanged when not observed;
do not claim full global dialogue state tracking. The routing/service and
active intent are source supplied. If a user turn contains multiple
frames, it remains part of each observed stream but X292 single-frame
proposal contract cannot propose on that turn. Count these observations.
All candidate proposals must match service and exact source offset; no
gold state in proposal features. State maps and origin IDs are
service-local and include dialogue, turn and service. Scope/known
absence/unknown and casefolded value hash matching as in X295.

Fixed simulated review every fourth subsequent observation per service
stream, offset SHA256("x297-review:"+dialogueID+"|"+service) mod4.
Count review at service-observation level, so a user turn with several
service frames can use multiple reviews. Annotated oracle only confirms
true unchanged or exact supported single proposal; never reveals missing
values. Unlike real review, this is error-free adjudication against the
source label, not a real person, and it cannot restore missing
information. No actual memory or tool writes.

Same six policies blind, verified-retain, global clear within observed
service, active-intent schema clear, candidate clear, privileged oracle
change mask. No change in projection implementation. Report all 4,816
observed after-states, wrong known value/absence, valid positive,
valid absence, exact full value set, complete exact observed states,
unknowns, invalidations and review counts, and peak RSS/CPU/wall
including fit and preflight. Primary schema gate unchanged: zero wrong
known; >=15% relative and >=20 absolute more valid positive entry-turns
than global; >=20% positive recall; fewer wrong known than verified
retain. Oracle mask explicitly upper-bound only, not fair cost or
deployable policy.

Retain source IDs, nonliteral span digests, slot offsets, changed/intent
scope metadata, review decisions, and SHA256 of full canonical
service-local state (including origin) for all six policies. No raw
utterances, literal values or serialized learned weights. Independent
reference replay reconstructs proposals, previous states, review
positions and each complete canonical service-local ledger digest, and
checks all 28,896 policy states and aggregate scores. Six corruption
controls including changed value, origin, missing state, unknown vs
absence, cross-service origin and omission. Repeat exact receipt bytes.
Declare no power, no human time, paid compute or generalized autonomous
safety claim.

Run:
`python -m tools.x297_service_stream --train /tmp/sgd-train-x292 --test /tmp/sgd-x297 --previous /tmp/sgd-pinned/test /tmp/sgd-fresh /tmp/sgd-x293 /tmp/sgd-x294 /tmp/sgd-x295 /tmp/sgd-x296 --output /tmp/x297`.
Audit with `python -m tools.x297_service_stream_audit` using same arguments.
