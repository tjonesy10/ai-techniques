# X552: revision-bound dependency confirmation

Retrospective integration of all X551 copy receipts, not an independent
holdout or evidence of actual user approval. Use the pinned X551 cue.jsonl
from main 926b3199febff835af2778af7f7785a154669a9b; verify SHA256 e9da54f539e336d0fa8511b9e290c60305fb9036b424d2a32d5216e354806fe6.
All 199 copy annotations are eligible because X551 full menus covered all;
all 338 literal cases are controls, not inferred references. Use only hashes
of prior slot value strings, source slot ID and confirming turn. Use the
first lexically sorted matching digest if multiple; record chosen digest.
Fixture signer confirms exact source slot and snapshot identity, target
slot, its task revision and both source/target permission epochs; no real
booking, communication or live user intent. Two modes: snapshot retains
the expressly approved historical value while marking it historical after
source revision; refresh-required holds on any source revision (even same
value). Both hold after scope revocation or approval revision; restoring a
grant never revives old authority. After revision, issue a new confirmation
explicitly choosing the new value. No automatic approval or dispatch.

Comparison: intentionally unsafe value-only rule which regards matching
digest as sufficient; primary comparison is integrity and not performance.
A source-slot collision is unsafe under identity-sensitive contract even
if digest matches. Exercise initial publication, duplicate retry, identical
value revision, changed value, source revoke/restore, target revoke/restore,
new confirmation, altered receipt and validly signed but wrong scope/slot
contract, all 10 natural same-value collision cases plus a synthetic equal-
digest sibling per case. For literal controls, no approval and all hold.
Atomic SQLite local publication keyed by target+approval revision; snapshot
historical flag is derived at read rather than in immutable receipt. Actual
abrupt exit before/after commit at first 12 eligible cases, 24 exits per
direction; replay with fresh DB reverse case order. Independent oracle derives
expected states directly from frozen source rows and scenario rules, and
compares exact per-case trace including chosen identity, digest, statuses,
historical flag, mutation outcomes and cardinality. No raw conversation text.

Six integrity gates: every source receipt verified and processed exactly
once in each direction; all authorized initial and explicitly renewed
publications exact; both modes match revision semantics; all disallowed
mutations and scoped/revoked/stale grants held, literal controls held;
all pre/post-commit crash retries reconcile once; independent oracle and
reverse replay agree. Record both modes, total CPU/wall and unsafe baseline
wrong-identity accepts, SQLite bytes. Functional integration only: no
generalization, true user authority, cost adoption or energy claim.
