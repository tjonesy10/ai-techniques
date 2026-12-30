# X552 retrospective dependency confirmation

[Preregistered protocol](../../docs/cross-service-dependency-protocol.md).
The source is the 537 previously observed X551 hash-only annotated receipts,
not a new holdout. Their 199 copy and 338 literal cases are replayed twice,
once per approval mode, and in both case orders. The fixture reviewer selects
the annotated compatible source, not a model. No real user approval, booking,
external tool action, or disclosure occurs.

## Results

All six integrity gates passed. Per replay: 1,074 independently checked
scenario traces, 398 copy-mode cases, 676 unapproved literal holds, 796
immutable initial and renewed publications. All 398 synthetic equal-digest
sibling submissions, all 20 natural same-value wrong-source substitutions,
all wrong-scope signatures, all altered signatures, and all stale scope
epochs held. Value-only comparison would accept 816 invalid substitutions
or same-value revision attempts. It is a deliberately inadequate diagnostic,
not a competitive implementation.

Snapshot approvals remain readable as expressly historical observations
after source revision; refresh approvals hold even when the value matches.
Permissions are checked for both source and target. Source-grant restoration
requires a fresh confirmation before target revocation is tested separately.
A fresh target revision and confirmation permits the new value; old
receipts never become current. All 24 actual child process exits per
replay reconcile to one publication per approved revision. The independent
oracle derives exact expectations from the pinned receipts, not from the
implementation, and reverse case order produces an identical trace hash.

Forward/reverse parent plus child CPU 9.047/11.151 s, wall 9.215/11.393 s,
SQLite 2,813,952 bytes each. Combined real 20.905 s, user 15.220 s, system
5.274 s including source load, serialization and auditor. No peak RSS,
energy, model, or production security claim. One development replay exposed
a masked target-revocation check: the old source grant was already invalid.
We added an interim approval and a pre-revocation eligibility assertion
without changing the cohort or gate. A subsequent timing pass added child
CPU. The final frozen trace is identical across the two corrected replays.
The source labels and fixture keys supply authority for this test only.
This module does not yet integrate live proposals or the persistent worker's
other report types.

## Reproduce

From repository root:

```bash
python3 -m tools.x552_dependency runs/X551-heldout-001/cue.jsonl runs/X552-dev-001
python3 -m tools.audit_x552 runs/X551-heldout-001/cue.jsonl runs/X552-dev-001
cmp runs/X552-dev-001/forward.jsonl runs/X552-dev-001/reverse.jsonl
python3 -m unittest tests.test_x552_dependency -v
```

The runtime uses a local SQLite transaction, immutable source/offer/approval
records and domain-separated fixture HMAC. It assumes trusted source and
offer writers and database integrity, not adversarial filesystem or key
security. The receipt binds target, source address, source revision and
approval identity. Read results are historical only when permitted by the
explicit snapshot mode; never silently follow a changed upstream value.

Next: share one source obligation across multiple dependent tasks under
independent scopes; test selective revalidation, conflicting revisions,
and recovery on real annotated timeline rather than isolated case namespaces.
Compare direct recomputation before promoting a more complex scheduler.

Validation: all 4,648 ledger records, 61 pinned resources, preregistration,
derived findings/frontier/site, internal links and whitespace checks passed.
Full pinned dependency suite: 646 tests, 645 passed and one skipped.
