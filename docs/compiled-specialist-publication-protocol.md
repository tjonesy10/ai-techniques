# X567: transactional publication fence for compiled specialists

X565 demonstrated a head-only reduction in CPU for known affine revisions, not
safe deployment. X496 checks artifacts before execution, but a long-running
worker can finish after its authority has changed. Exercise the actual two
pinned X494 fitted heads using X565's already reviewed coordinate transforms.
This is a local synthetic authority and concurrency conformance test, not
semantic accuracy, a new feature migration, or a model-level speed claim.

For depths 1 and 2, four independently created DB histories per replay
(stable, same-coordinate revision bump, coordinate revision change, other
scope revision change), plus two crash histories per depth (exit before/after
commit), seed 56701/56702. Use two scopes A/B, monotonically increasing source
authority epochs starting at 1, transform index initially 0; advance A to
epoch 2 with transform 0 or 1, or B to epoch 2 with transform 1. Worker starts
with an independently pinned X565 source head, derives compiled head,
records complete binding (scope, authority epoch, depth, transform,
base head SHA256, canonical manifest SHA256, compiled coefficient bytes
SHA256, request vector SHA256). Inputs are deterministic 3072-coordinate
dyadic FP64 vectors (random integers -16 to 16 / 256); one per depth/history.
No actual user data or authorization. The SQLite authority table is trusted
fixture state; unkeyed digests are identity, not authentication.

Child process reads current A, constructs fused-score proposal and verifies
against explicit old-coordinate reference within 1e-9*(1+abs(reference)),
same release decision (hold if abs score <=1e-8), then signals readiness.
Parent updates authority in a different SQLite connection after readiness
and permits child to finish. Candidate publication runs BEGIN IMMEDIATE,
rereads exact current binding in the same transaction as insert, and refuses
stale identity even when numeric result is unchanged. Use stable scope as
key plus request ID; identical current retry returns exact stored receipt,
conflicting replay holds. Separate candidate control deliberately omits
the final epoch/identity recheck, in a separate local DB only. Report
counterexample, never deploy that control. Other-scope changes must not
invalidate A. Bound transaction work, no numerical inference inside lock.

For stable/crash histories compare original and resumed receipts; crashes
use os._exit immediately before COMMIT (exit 71) and immediately after
COMMIT (exit 72); retry on newly opened connection. Expect first settlement
after precommit crash; exact replay after postcommit crash. Parent waits for
ready with timeout and verifies actual exit codes. Stale receipts in the two
A-change cases must hold and store zero rows even on replay; baseline
check-before-only accepts both. Other scope and stable both settle. Each
current history tests conflict with alternate valid input and corrupted
binding (scope, epoch, transform, base, map, artifact, vector), incorrect score
or decision. Mutation attempted with independently matched request and current
source check; regenerate identity digest for each. Store rows only within
fixture DB; record exact proposal and canonical receipt digests. Baseline only
runs four ordinary histories; no baseline crash claim.

Independent audit reconstructs original rational head scores directly from
NPZ coefficient binary values and dyadic vectors, verifies canonical binding
and receipt against exact oracle, expected histories and durable row counts;
does not import production gate. Repeat forward and reversed schedules
with fresh databases, identical canonical records excluding runtime timings.
Six gates: (1) both pinned heads and 12 histories per replay; (2) all
current safe rows agree with oracle, no wrong/stale safe dispositions,
both same-coordinate and changed-coordinate stale baselines exhibited;
(3) conflicting input and all binding/score mutations held, no changed
receipt; (4) all four actual process exits per replay and retry counts
match; (5) independent oracle and full canonical reverse replay match;
(6) prior source epoch changes never invalidate unrelated B/A scope.
Record wall, parent/child CPU, peak RSS, not adoption or economics; compare
same-identity safety rather than assume lower CPU. Stop after 120 seconds per
replay, retain negative findings. No paid compute or power measurements.
