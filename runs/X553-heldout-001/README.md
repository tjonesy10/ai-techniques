# X553 shared-source revalidation on annotated dialogue timelines

[Preregistered protocol](../../docs/shared-source-revalidation-protocol.md),
published as 7e3d24cae7b5c43c415d8c8a64e3dbce8dd0c9a7 before downloading the
new shard. Pinned MultiWOZ 2.2 development shard 002 contains 488 dialogues;
no exact full-utterance sequence or ID overlaps with the three previously
used shards, no within-shard duplicates. All processed. This is a new
publisher-annotated split, not a secret test.

## Decision

Keep the simple complete per-dialogue revalidation baseline. The reverse
source index reduced exact eligibility checks by 50.50% (1,212 to 600)
but did not reduce total CPU in either dialogue order. Both arms produce the
same complete trace. The workload has very low natural fanout and revision
frequency: one source is referenced by more than one real copy annotation
(maximum two) and only one natural source update occurs after confirmation.
Do not extrapolate this result to high-fanout orchestration or to every
possible index implementation.

Across each arm/order: 298 annotations, 77 eligible singleton confirmed
copies, 9 unsupported copies, and 212 literal holds. Each confirmed copy
becomes two fixture-scoped obligations, 154 total. Across 3,779 events,
1,212 exact per-task dispositions: 820 current, 5 historical, 387 held.
Four historical and four held dispositions occurred at actual user turns;
the remaining changes include synthetic scope challenges. All 50 volatile
scheduler resets reconstructed from the SQLite approval records and agreed
with independent replay. No scope restoration revived old confirmation.
No actual external effects, live authority, or user intent inference.
All six integrity gates passed; separate economic gate failed.

| Order | Full CPU (s) | Index CPU (s) | Full wall (s) | Index wall (s) |
|---|---:|---:|---:|---:|
| Forward | 6.023 | 6.191 | 6.100 | 6.299 |
| Reverse | 6.211 | 6.300 | 6.311 | 6.409 |

Index has 2.78%/1.42% higher CPU. Database bytes are equal within each order
(1,146,880 forward; 1,142,784 reverse). Includes source parsing, source revision
installation, confirmation, index construction, eligibility, rendering and
serialization of all dispositions; excludes independent offline audit and
initial download. Shell total 25.265 s, user 19.327 s, system 5.544 s.
No peak RAM or power measurement. Two earlier complete measurements
(preliminary and repeat1) also fail the economic gate; preliminary overlapped
dependency installation, repeat1 included a short unit check. Final timing
was rerun without concurrent experiment/test work. All four trace hashes
match in every measured repeat. First incomplete attempt had an unqualified
source scope name, fixed without changing protocol or cohort; independent
audit initially had a canonical Unicode serialization discrepancy, fixed
to match the documented receipt hashing convention. Diagnostic retained.

The index is a process-local scheduling hint, not a durable proof of
eligibility. The runner is the single serialized event writer; unknown
events or lost cache require reconstructing and revalidating from current
records. Every actual report publication still must use the X552 exact
transactional check. The held-out test checks eligibility only, not actual
publications, and volatile reset is not a real abrupt process exit.
Source and target authority are simulated by public fixture signer.

## Reproduction

Fetch the four source files from the publisher's pinned revision:
https://github.com/budzianowski/multiwoz/tree/fe0c8e65cfcd8462bd33c86e35f21addc84ca82b/data/MultiWOZ_2.2
Preserve the dev/test directory layout. New blob and previous SHA256 pins
are validated in the runner. No raw dialogue utterances or values in the
committed trace, only IDs, slot names, value digests and dispositions.
From repo root, with source data in `/tmp/x553-source`:

```bash
python3 -m tools.x553_shared_source /tmp/x553-source /tmp/x553-replay
python3 -m tools.audit_x553 /tmp/x553-source /tmp/x553-replay
sha256sum /tmp/x553-replay/*.jsonl
gzip -dc runs/X553-heldout-001/canonical.jsonl.gz | sha256sum
python3 -m unittest tests.test_x553_shared_source -v
```

All four canonical JSONL streams are byte-identical; only one compressed
copy is committed (uncompressed SHA256
ea5ddfbfc58093f00fddb5a0e1f9309948f8e3d565bcad19df37d44f7a259ba2).
The independent audit reads original publisher annotations with separate
set/version/scope logic. Two focused tests cover repeated-source mutation
back to an old value and ambiguous/literal holds.

Next: do not tune scheduling on sparse taxi copy labels. Identify a
substantively different workload with high real dependency fanout and
revision history (e.g., public build-task graph with recorded changes)
before assessing adaptive scheduling. For the integrated worker, attach
explicit confirmed references to actual report compositions rather than
adding another scheduling layer. Use exact direct scans on small scopes.

Validation: all 4,651 ledger records, 61 distinct pinned resources,
preregistration, generated findings/frontier/site, internal links and
whitespace checks passed. Full pinned suite 648 tests, 647 passed, one
skipped; two focused tests passed. No deployment or energy claim.
