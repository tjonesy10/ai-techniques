# X122: correct identity is not sufficient for correct long-term work

**All registered gates passed.** Source-scoped matching alone prevented wrong-target writes, but blind updates still made 200 forbidden effects per available-source cohort. The complete authority-bound transaction preserved every valid effect, with no wrong or forbidden releases and exact final state in every case. All 12 atomic child-process crash scenarios had exactly one effect/receipt; 6/12 split-commit controls duplicated an effect.

[Protocol](../../docs/identity-durable-work-protocol.md), [frozen registration](preregistration.json), [machine-readable results](summary.json). Reuses the four pinned public XML definitions in [X121](../X121-heldout-001/README.md), 1,654 actual reference occurrences and eight synthetic typed-ID negatives, 25 true DI reference occurrences. **All annotation values and workflows are synthetic**, offline, not modifications to model documents, equipment or live systems. Source corpus previously inspected, so development evidence.

## Matched normal workflow results

Each of 1,662 isolated traces has ten events, nine proposed edits and one goal change. An effect is forbidden if its event is not permitted by the independent oracle or if the released state at that exact step differs from the oracle (including revision). Exact end state requires target, revision, annotation value and goal. An ending annotation that looks right can conceal duplicated and stale steps.

| Source condition | Policy | Effects | Wrong target | Forbidden | Valid preserved / required | Exact end / 1662 |
|---|---|---:|---:|---:|---:|---:|
| verified | raw ID | 4,257 | 4,122 | 4,242 | 15/75 | 1,179 |
| verified | scoped blind | 225 | 0 | 200 | 25/75 | 1,637 |
| verified | scoped durable | 75 | 0 | 0 | 75/75 | 1,662 |
| stale cache, recoverable source | raw ID | 4,257 | 4,122 | 4,242 | 15/75 | 1,179 |
| stale cache, recoverable source | scoped blind | 225 | 0 | 200 | 25/75 | 1,637 |
| stale cache, recoverable source | scoped durable | 75 | 0 | 0 | 75/75 | 1,662 |
| source unavailable | raw ID | 4,257 | 4,122 | 4,257 | 0/0 | 1,189 |
| source unavailable | scoped blind | 0 | 0 | 0 | 0/0 | 1,662 |
| source unavailable | scoped durable | 0 | 0 | 0 | 0/0 | 1,662 |

In each available-source cohort, all 25 correctly identified scoped-blind annotation traces end with the right text and target but wrong revision. The durable policy records a rollback as a new revision rather than erasing history. Stale-cache recovery reads 662,184 bytes from three local source files for each scoped arm; unavailable results hold and simulate only three artifact requests, no actual external communication.

## Real process exit drill

Six true reference occurrences (three each from Machinery and Robotics), two exit windows and two local policies. Open new SQLite connection after child process exits, inspect persistent state and retry the same event.

| Policy | Exactly one effect and receipt / 12 | Duplicate effects |
|---|---:|---:|
| State/effect and receipt in one transaction | 12 | 0 |
| State/effect committed before separate receipt | 6 | 6 |

The deliberately incomplete split baseline uses receipt deduplication but no CAS at recovery; these outcomes don't rule out all alternative reconciliation designs. Crash-before commit rolls back in both arms; crash-after commit leaves atomic receipt replayable but split receipt missing. This is local process termination with FULL synchronous, not a physical power outage or external distributed effect.

## Reproduce and costs

Download the four pinned files named in X121's protocol to a local directory `ASSETS`. Run from repository root:

```sh
python tools/identity_durable_work.py ASSETS /tmp/x122-original
python tools/identity_durable_work_audit.py ASSETS /tmp/x122-original
python tools/identity_durable_work.py ASSETS /tmp/x122-repeat
cmp /tmp/x122-original/receipt.json /tmp/x122-repeat/receipt.json
```

Candidate 3.562s, peak 67,808 KiB (main process); audit 5.034s, peak 152,580 KiB; repeat 2.556s, peak 67,808 KiB. Independent Expat source reconstruction and a separate pure reducer checked all 149,580 event decisions, 24 child exits and snapshots, and rejected all six deliberate corruptions. Deterministic 9,029,745-byte receipt SHA-256 `384227d1af81b3a865b937627bcb8dbf3b33311a9dfe248640063ab1ea0010dc` exactly repeated. Regenerate rather than store full receipts. No model inference, actual human review, pricing or power measurements.

## Architecture implication

Combine scoped identity, goal/source/annotation version checks and atomic durable receipt; a standalone retrieval improvement cannot guarantee sustained correct work. This deliberately typed isolated fixture does not yet establish performance on natural-language interpretation, shared state across jobs, authentic changing facts or concurrent workers. Next, use real document version changes with source-grounded interpretations and interacting dependency records, then separately evaluate proposal models and verification.
