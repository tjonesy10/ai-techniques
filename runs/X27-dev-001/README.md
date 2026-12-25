# X27 local checked-action integration

[Protocol](../../docs/versioned-action-proving-ground.md); [report](report.json). All 384 paired template outcomes and 18 concurrent rotation tests matched the independent recount. All three modes use the same immutable registration and atomically keyed local receipts.

| Policy | Effects (128 scenarios) | Effects outside citation + review-epoch contract | Old-epoch effect after rotation among 6 races |
|---|---:|---:|---:|
| Current truth | 96 | 56 | 3 |
| Current cited trace | 48 | 8 | 3 |
| Cited trace + registered epoch | 40 | 0 | 0 |

The trace gate blocks unsupported jumps, a true final answer with an invalid earlier step, a foreign source reference, wrong final claim, replaced source, and a stricter rule with an omitted audit citation. Exact source identity allows equivalent added evidence and unrelated note edits without blocking; it deliberately requires a new review when the only cited source is replaced by an equivalent source. Epoch check blocks a previously reviewed proposal even when the rule text and evidence are unchanged. This is a policy decision rather than universally required behavior. The five accepted templates include the collision template which is equivalent to fresh on initial registration; do not treat 128 correlated variants as independent trials.

All 24 real post-commit subprocess exits recovered original receipt after revocation, 384 incorrect-binding attempts and 384 changed immutable registrations rejected, 384 registration retries preserved the original binding. Four deliberately invalid verifier inputs rejected. Total run 1.91 s; no energy inference.

Race coverage caveat: the scheduler picked execution-before-rotation in all six epoch-trace races; truth and trace each experienced three rotation-first races. The ordered epoch-only (and stricter) sequential fixtures independently exercise rejection after rotation, but the candidate's contended rotation-first branch was not observed. Next force both transaction orders with lock barriers rather than claiming exhaustive concurrent interleavings. Policy authority and event ingestion remain trusted local interfaces, no authentication, hostile database, remote effect, natural-language grounding or physical power loss was tested. Never equate proposal registration with human approval.
