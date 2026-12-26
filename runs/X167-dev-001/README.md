# X167 — atomic current-source research task receipts

**All preregistered gates passed.** A local transactional SQLite task board composes the actual restricted text adapter, checked claim compiler and source-match dependency signature. Each prepared answer is bound to the task revision and all relevant source matches; publication recomputes under one write transaction before committing. This is a local research receipt, not an external side effect or arbitrary-language agent.

96 actual-ledger controlled-query scenarios with simulated source/goal edits, two publication attempts each. The first uses the prepared original response, the second re-prepares from current evidence. Each scenario closes/reopens its database.

| First attempt | Count | Second attempt | Count |
|---|---:|---|---:|
| Published | 16 | Newly published | 48 |
| Stale source held | 48 | Already published | 16 |
| Stale goal held | 16 | Ambiguous held | 28 |
| Ambiguous held | 12 | Unknown held | 4 |
| Unknown held | 4 | | |

All 192 phase decisions correct, no stale publication. The counterfactual baseline would have released 48 stale previously ready responses. 64 current tasks ready, all retried without duplication; 32 correctly held. Current view excludes historical receipts whose goal version or source-match fingerprint no longer matches; unit tests explicitly cover a new alias invalidating a previously published historical response.

24 additional isolated process-exit tests (12 before commit and 12 after commit but before acknowledgement) restarted and retried the exact prepared receipt. Before-commit crashes left zero published rows and retry created one; after-commit crashes left one and retry returned it. All ended with exactly one committed current receipt. This is local SQLite behavior, not a distributed or external API exactly-once guarantee.

Independent replay verifies source and goal versions, explicit matches, numeric content, release status, publication identity and recovery. Six tampered receipts rejected; byte-identical semantic repeat. Whole replay wall time 4.346s first and 5.637s repeat; peak process RSS 18,532/18,152 KiB; per-scenario DB 233,472–237,568 bytes, including all 297 source records. Wall time includes subprocess crash checks and SQLite initialization; no power claim.

## Reproduce

```sh
python tools/x167_run.py --make-plan
python tools/x167_run.py
python tools/x167_run.py --repeat
python tools/x167_audit.py
python -m unittest discover -s tests -q
```

[Protocol](../../docs/atomic-research-task-board-protocol.md), [frozen plan](plan.json), [audit](audit.json), [source manifest](source-manifest.json). The [reusable board](../../tools/research_task_board.py) persists task versions and prepared/publication receipts. Current claims must be derived from authoritative current source observations, not cached answer prose. Next: multi-task scheduling with shared sources and true writer contention, then independently authored semantic requests. Do not extrapolate to uncontrolled model instructions or irreversible external effects.
