# X295: uncertainty-safe rolling world state with incomplete review

A single correct span and slot is not enough for reliable memory. X290
demonstrates exact truth maintenance with declared dependencies; X292 finds
82% ungated supported proposals but fails admission. This experiment asks
what happens over complete sequential conversations when some turns are
not successfully reviewed. The central question is whether invalidating a
schema-defined scope safely retains more useful memory than forgetting
everything, rather than silently preserving stale values.

Original SGD publisher e852981ae34990f4358979625854259302feaa78, CC BY-SA
4.0. Fresh test shards 013–015, disjoint from X291–X294. All dialogues with
exactly one service and exactly one frame for that service at every user
turn, at least two user turns, are included. Initial full annotated state
is supplied as a privileged starting ledger. This is a limited diagnostic:
multi-service dialogue, unknown service and already unreliable initial
state excluded. At every subsequent user turn, use unchanged X292
factorized proposer if X292 source contract has eligible intent/slot
candidates (refit from pinned train; required model SHA256 same X292).
No current or previous gold state input to the proposer. All following
user turns included in evaluation, including unknown intent, no-op,
unsupported/multiple/categorical changes. Review budget is fixed
online by position (every fourth later user turn with a deterministic
per-dialogue offset SHA256("x295-review:"+dialogueID) mod4); no lookahead,
confidence or outcomes select reviews.

Known slot map stores either a nonempty tuple of casefolded literal-domain
value hashes, an explicitly known absent entry (empty tuple), or no
entry = **unknown**. Each known entry binds its originating turn ID.
Reference is current annotated state of each schema slot. Known semantic
validity requires known nonempty values be a subset of annotated current
values; a known empty entry is valid only if current state has no values.
Separately score exact full set, since valid subset is not complete memory.
Candidate stores the one observed literal (not all annotation aliases).
Keep positive and absent facts separate; stale known absence is wrong.

Simulated review is intentionally strong but bounded: at a reviewed
turn returns (i) verified no change if annotated state truly unchanged;
(ii) verified one change if X292-supported and chosen exact slot/span
matches gold; (iii) unresolved otherwise. A no-change receipt does not
restore previously unknown facts. Review never supplies corrected values or
a full state refresh. It certifies no other changes only in (i)–(ii).
This is an annotation oracle, not actual reviewer accuracy or time.

Six policies:
- **blind**: apply all available proposals without review, keeping prior
  values, no uncertainty marking.
- **verified_retain**: only apply verified single change; otherwise keep
  known entries, which can be stale.
- **global**: verified no change/one change keep unaffected known facts;
  unresolved/unreviewed event clears all known fields.
- **schema**: same verified behavior; otherwise clear all required/optional
  active-intent fields; if intent unavailable, clear all service fields.
- **candidate**: same verified behavior; otherwise clear only proposed field
  (fallback to schema scope if no proposal).
- **oracle_mask**: diagnostic upper bound; same verified behavior, otherwise
  invalidates exactly changed annotated slot keys (privileged scope).
  Not deployable, do not count as equal evidence or comparable cost.

All policies start from identical known state. At each later turn score
every schema field including unknown, known valid literal, known exact set,
wrong known value, wrong absence, retained correct positive, absent,
complete exact states, and source/review provenance. Count reviewed turns,
resolved/unsupported, candidate and source coverage, scope invalidation
counts, CPU/wall and peak RSS. Primary schema gate: zero wrong known on
all after-turn states, >=15% relative more valid positive entry-turns than
global (and at least 20 additional), valid positive recall >=20%, fewer
wrong known than verified_retain. If global has zero correct positive,
require at least 20 more. Preserve negative and oracle bound. No model
generation beyond inexpensive frozen scorer, actual tool or memory
effects, paid compute or power.

Independent audit reconstructs reference from raw source and separately
replays six policies with immutable origin receipts, verifies proposal span
presence and model replay on frozen inputs, source labels, review schedule,
all after-turn states, and malformed/stale/unknown-vs-absent controls.
Archive metadata and digested states only, no original text or literal
values or trained weights. Full repeat on frozen source, no claim of
general-world memory or real authorization.
