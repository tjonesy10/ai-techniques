# X558 — advisory routing cannot infer an absent contract

[Preregistered protocol](../../docs/schema-worker-advisory-protocol.md)
published at `f1ef02604d7b9a5f713a58b2aab250fb14036cd5` before reading
fixture outcomes. Eight new files in the same pinned MIT JSON Schema
Test Suite source family as X525; 11 eligible single-keyword groups
and 53 published tests. This is source-assisted qualification of
local validation, not actual user instructions or unseen domain
generalization. No upstream code was executed or raw text redistributed.

Each source test's description is a request; the exact data is separately
bound to its target. The published group title and keyword form the
catalog. Candidate ranking sees description, not label or input value.
Independent fixture reviewer confirms the actual group identity; when
absent from a two-choice menu, a new revision offers all 11 groups.
The persistent worker enforces identity, source digest/revision, target
instance digest and current approval, then compares a handwritten
scalar evaluator with jsonschema 4.26.0. The independent auditor
checks each against the pinned publisher label and reconstructs all
receipt fields and score ordering.

| Initial menu policy | Top1 | Top2 | Correct work | Options shown including fallback | Review rounds |
|---|---:|---:|---:|---:|---:|
| Full catalog (alphabetical) | 4/53 | 9/53 | 53/53 | 583 | 53 |
| Word overlap shortlist | 4/53 | 12/53 | 53/53 | 557 | 94 |
| Char-trigram shortlist | 8/53 | 16/53 | 53/53 | 513 | 90 |

The char shortlist saves only 12.0% of options; 1.698 requests per
case instead of one round. Word saves 4.46% and requires 1.774 rounds.
These counts cover initial work and fallback only; identical
subsequent full-menu revocation/revision checks add 1,166 displayed
options and 106 rounds to **every** arm, weakening savings further.
Actual human time was not measured. In 34 of 45 wrongly ranked
char top-one proposals the wrong schema nevertheless returned the
right boolean. Outcome agreement alone would mask those wrong
contracts. The same phenomenon occurs in 35 of 49 wrong word
proposals. No correctness or authority inferred from the verdict.

Post-hoc error diagnosis: 29 normalized descriptions; 14 describe
multiple different group identities, covering 38 of 53 rows. Even an
oracle deterministic top-one mapping from those normalized
descriptions alone could match at most 29 of these 53 labels. A richer
source or clarification is needed; more sophisticated inference over
the same normalized text cannot resolve exact identity reliably.
This is a descriptive cohort bound, not a general language-model
ceiling or a preregistered acceptance gate.

Every arm recovers 53 independently correct initial publications
and 106 renewed publications; 477 exact receipts per replay.
The fixture rejects 371 controls per arm (no approval, wrong source,
instance, revision, revoked/restored grant and stale refresh).
Two abrupt real exits per arm (before/after SQLite commit) reconcile
exactly; duplicate deliveries reuse the immutable receipt. The
same-value source revision check is isolated by renewing valid
authority before revision, rather than masked by the revocation.
Reverse case order produces byte-identical normalized traces.

All six integrity gates pass; both menus fail the two review-burden
adoption gates. CPU seconds per initially correct task, including
source setup, all test controls/renewals and child processes:
full .02088/.01882, word .01787/.01564, trigram .01671/.01904.
Not a repeatable advantage and fixture review cost is excluded.
Full shell wall 3.070/2.968 s; CPU 3.047/2.947 s; parent peak RSS
21,388/21,140 KiB (not a simultaneous whole-system memory measure).
SQLite per-arm final sizes 684,032–733,184 bytes. No energy or
monetary estimate. Fixture authority assumes trusted local source,
reviewer and database. No live permission, arbitrary schema,
or production security claim.

## Reproduce

Acquire the eight raw validation/tests files and LICENSE at the
pinned commit into ASSET_ROOT with the original basenames. Install
pinned requirements plus jsonschema==4.26.0. Run from repository root:

```sh
python3 -m tools.x558_schema_work ASSET_ROOT /tmp/forward
python3 -m tools.x558_schema_work ASSET_ROOT /tmp/reverse --reverse
python3 -m tools.audit_x558 ASSET_ROOT /tmp/forward/trace.json /tmp/reverse/trace.json
python3 -m unittest discover -s tests -p test_x558_schema.py -v
```

Each trace contains IDs, ordered group identities and hash-bound
receipts, not raw source descriptions or instances. Local database
files deleted after measuring; exact receipt payloads compressed.
Full pinned regression: 662 tests, 661 passed, one skipped. All
ledger, resource, preregistration, derived artifact, link and
whitespace checks passed.

Next: qualify whether explicit type/category evidence (available from
the actual authorized source, not leaked gold labels) can eliminate
irrelevant candidates and ask a targeted question about a missing
bound on a fresh schema family. Do not tune a more expensive model
to resolve these inherently ambiguous descriptions. Keep exact
identity and authority independent even when the answer agrees.
