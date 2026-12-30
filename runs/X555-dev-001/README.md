# X555: atomic two-source revision-bound package comparison

[Protocol](../../docs/multi-source-comparison-protocol.md), preregistered
in f6a72e1551e1fa8fb8582feb5e86bd4b2f7d4c5b before this run.
This is retrospective integration on the same 12 public Cargo.lock files
as [X554](../X554-heldout-001/README.md), not a new held-out cohort.

## Findings

Six integrity gates passed. For each of six aligned ripgrep/Ruff release
pairs, two independent fixture-approved source roles compose one report
in a single local SQLite transaction. The comparison uses exact package
tuples, not just names. These are declared lockfile identities, not
evidence of runtime dependencies or version compatibility.

| Aligned pair | Left packages | Right packages | Exact shared | Shared names with different identity sets |
|---|---:|---:|---:|---:|
| 14.1.0 / 0.11.0 | 57 | 472 | 5 | 33 |
| 14.1.1 / 0.11.1 | 61 | 475 | 20 | 33 |
| 15.0.0 / 0.11.2 | 61 | 475 | 13 | 26 |
| 15.1.0 / 0.11.3 | 61 | 477 | 11 | 29 |
| 15.2.0 / 0.11.4 | 59 | 478 | 3 | 36 |
| 16.0.0 / 0.11.5 | 64 | 478 | 3 | 38 |

Across forward, reverse source-arrival and recovery replays, independent
raw TOML membership loops verified every one of 180 immutable aggregate
rows (60 per replay, including scope diagnostics) and 36 immutable source
rows. All 36 main reports match the corresponding task and mode byte-for-byte
across replay orders. Each replay held 12 half-approved
requests, 12 fully signed wrong-source/wrong-target combinations,
72 mutated output receipts, and 96 scope revocation/restoration controls.
Each replay checked 20 source update dispositions: refresh holds after
either source changes; snapshot identifies which source became historical.
Restoring permission does not resurrect the old approval. Fresh
scope-diagnostic task pairs allow each role and epoch revocation to be
tested independently before main approvals. All 36 duplicate publication
retries returned the existing exact record.

Recovery exercised 24 actual forked process exits: before SQLite commit
(exit 77, zero aggregate rows) and after commit (exit 93, one row) on
each pair/mode. Retry reconciled to one publication. The final auditor
recomputed every record and fixture signature and checked 696 recorded
control events against independent expected dispositions. Main canonical
SHA256: becc2fe4eb33cc5f423bde7a457c01926b052d98c2917a19d796f62bb653f09c.

## Cost

| Replay | Parent CPU s | Child CPU s | Wall s | Exact set arithmetic only CPU s | SQLite bytes |
|---|---:|---:|---:|---:|---:|
| Forward | 1.5942 | 0 | 1.6019 | .00958 | 503808 |
| Reverse | 1.7246 | 0 | 1.7336 | .00734 | 499712 |
| Recovery | 1.2425 | .1863 | 1.4290 | .00869 | 503808 |

Complete measured 4.907 s wall, 4.165 s user, .725 s system for three
replays. CPU includes raw pin parsing, approvals, validation,
persistence, mutations/retries and trace construction; separate direct
arithmetic diagnostic excludes I/O and controls, so no ratio is claimed
as a matched comparison. The costs buy explicit transactional
semantics, not faster set arithmetic. Independent audit/download outside
timing. First replay used assertion-only control checks; retained initial
timings and audit; added full actual disposition recording and replayed
without changes to runtime, schedule, thresholds or source membership.

## Reproduction and boundaries

Retrieve pinned lockfiles exactly as described in X554; do not execute
upstream code. Run from repo root with CPython 3.12 and stdlib SQLite:

```sh
mkdir /tmp/x555-replay
python3 -m tools.x555_multi_source /tmp/x555-source /tmp/x555-replay > /tmp/x555-replay/result.json
python3 -m tools.audit_x555 /tmp/x555-source /tmp/x555-replay
python3 -m unittest tests.test_x555_multi_source -v
```

Full regression suite: 653 tests, 652 passed and one skipped. Corpus/
resource/preregistration, generated findings/frontier/site, Markdown links
and diff checks passed.

The trusted local controller fixes left/right repo identities, task
target, and comparison mode. Source data and receipt are bound by hash
and stored atomically. No policy asserts human approval, no external
side effect, no SQLite adversarial tamper defense, no cross-service
distributed transaction, no inference or power measurement. Empty
local-source strings are only declared tuple values, not independent
proof of global equivalence. Use the direct exact comparator for
unregulated standalone calculations. For durable reports requiring
scope checks, the local composition is a candidate integration primitive.
Next separate semantic request qualification from report execution on
a genuinely new text source or independently labeled request, not
another retrospective exact graph timing sweep.
