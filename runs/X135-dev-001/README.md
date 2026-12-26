# X135: durable repair advisory board

**All five preregistered gates pass.** Real package-release metadata and independently checked optimal repair drafts now have a persistent local review inbox, original-byte archive, scoped review and replay. Plans are advisory only. No package is installed and source availability and policy revisions are simulated.

[Protocol](../../docs/repair-advisory-board-protocol.md) · [preregistration](preregistration.json) · [summary](summary.json)

## Reproduce

Use the exact X133 files pinned by [source manifest](../X133-heldout-001/source-manifest.json), run X134 per [its report](../X134-dev-001/README.md), and compare X134 receipt hash to its committed summary.

```bash
python -m tools.x135_run /tmp/x133-assets /tmp/x134-out/receipt.json runs/X134-dev-001/summary.json /tmp/x135-out
python -m tools.x135_audit /tmp/x133-assets /tmp/x134-out/receipt.json runs/X134-dev-001/summary.json /tmp/x135-out
python -m tools.x135_run /tmp/x133-assets /tmp/x134-out/receipt.json runs/X134-dev-001/summary.json /tmp/x135-repeat
cmp /tmp/x135-out/receipt.json /tmp/x135-repeat/receipt.json
```

View the actual local board:

```bash
python -m runtime.evidence_workbench /tmp/x135-out/archive.db inbox
python -m runtime.repair_advisory /tmp/x135-out/archive.db repair-001
python -m runtime.repair_advisory /tmp/x135-out/archive.db repair-001 --goal 1 --revision 1
```

The adapter validates the prior X134 complete proof receipt against its committed independent audit summary, validates all source-bundle bytes, and only authorizes identical archived drafts. Original source bytes are retained inside a compressed, content-addressed bundle, not merely hyperlinks. Goal, source bundle and revision scope bind each review. Both latest and explicitly historical drafts remain inspectable through the read-only CLI. The underlying trusted local SQLite API is **not** an authentication boundary, generic dependency resolver, security recommendation, or package manager.

## Results

54 preregistered inventory cases × 8 policy stages = 432 distinct scopes. The prior X134 audit is the semantic/optimization checker, rather than an oracle invented for this run. Independent X135 audit checks the archived draft bytes, state transitions and source bytes, including explicit non-publication.

| Observed outcome | Scopes |
|---|---:|
| Published verified advisory plan (current or historical) | 357 |
| Published catalog-infeasible finding | 14 |
| Historical result arrived too late; no publication | 56 |
| Current source unavailable; no verified draft | 5 |
| Total | 432 |

49 currently published advisory drafts, five unresolved source requests, 427 actual review assignments charged, 11 requests recorded (six recovered). 56 late results are retained historically, charged, and not published. 371 unique publications; 379 acknowledged publication outcomes include eight idempotent retries. 1,329 journal attempts include 17 cached acknowledgments and one committed child exit whose original acknowledgment was lost. Both actual process exit drills recovered and two actual CLI calls distinguish current and historical. Eight negative controls passed: modified goal/plan/scope, unknown scope, direct publication, altered bundle, missing or mutated source object. Corrupt source copies hide verified plan and publication.

59 original objects (29 JSON, 29 wheel headers, one manifest) total 915,037 bytes; compressed bundle 343,943 bytes, 62.41% smaller than its uncompressed originals, stored once by content hash. Entire local SQLite database 2,949,120 bytes including 1,745 content objects, history, drafts, and authority. Audit restored from archived event/source objects alone; original filenames and bytes matched the acquired snapshot. Full candidate 1.766 s (repeat 1.528 s), peak RSS 81,824 KiB; independent audit 4.790 s, replay inside audit 1.263 s, audit peak RSS 77,440 KiB. No network acquisition or measured power; no model or human reviewer calls in this replay.

The first frozen independent audit's outcome-count comparison failed because the child exit after commit created a journal row without returning an acknowledgment to the caller. Inspection confirmed exactly one extra `observed-verified` row and the matching original/retry pair. Corrected audit-only accounting was committed at `409c3f6510a1a3fc233a495845c8207f1f95c3a2` before rerunning; candidate and frozen gates unchanged. All 432 states then independently matched. Non-timing receipts and authority/archive manifest hashes were byte-identical across complete candidate runs.

## Next

A local knowledge worker can now persist one real type of independently verifiable advisory work through policy changes. The important remaining gap is interpreting user's natural-language goals and obtaining relevant evidence from evolving sources, then routing reliable formal tasks to this worker rather than assuming a model can authorize the work. Test on genuinely new user-style software questions and source changes, not more synthetic repeats alone. Separate language parsing and goal ambiguity from typed planning; benchmark an inexpensive baseline and a compact model against independently held-out text.
