# X326: A transactional mock shared-agent observation board

[Preregistered protocol](../../docs/bfcl-transactional-agent-board-protocol.md). Use 121 X325 delayed observations with original typed action, observed state scope and immutable result digest. A world update occurs after cached eligibility but before publication. Real temporary SQLite transaction rechecks state and publishes; actual child process exits before or after commit, followed by retry. Another actual source event for 73 cases tests dynamic freshness of already-published receipts.

| Measured outcome | Primary | Fresh replicate |
|---|---:|---:|
| Cached precheck would mislabel stale as current | 50 | 50 |
| Atomic board publication safe current | 71 | 71 |
| Atomic board publication stale historical | 50 | 50 |
| Actual exits before / after commit | 61 / 60 | 61 / 60 |
| Exactly one persisted board row and original receipt | 121/121 | 121/121 |
| Later views | 73 | 73 |
| Static once-current label subsequently stale | 11 | 11 |
| Static historical label subsequently safe | 2 | 2 |
| Revalidated later views correctly current / historical | 27 / 46 | 27 / 46 |

**All eight gates passed in both campaigns**; every hashed receipt matched. 242 actual child process exits, 242 exactly-once publication rows across campaigns. Primary wall 0.648s, aggregate CPU 0.645s, 121 tiny database files 3,469,312 bytes; fresh repeat 0.700s / 0.703 CPU s. Storage includes DB allocation/index overhead; not peak journal bytes. Source oracle trajectory only, independent flat/tree return/scope comparison at publication and later views.

The practical lesson: a board message stores the *observation*, its revision and what was verified at publication. The current view is **derived again** against the latest world state; do not permanently stamp a message as current. It matters even after publication was initially correct. This is local transactional mock state only, no actual Slack/ChatGPT messages or external effects, no arbitrary concurrency proof, no user authority or actual model-led task claim. No energy measurement.

[Report](report.json) · [Fresh repeat](audit.json) · [Hashed receipts](rows.jsonl)
