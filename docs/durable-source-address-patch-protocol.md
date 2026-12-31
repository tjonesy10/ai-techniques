# X571: durable source-bound atomic patch workflow

Integrate X570's exact typed pointer specialist with a local
transactional worker. Reuse all 42 already scored eligible public
conformance cases and unchanged source pins/admission; development
integration, not independent transfer. Source files remain inert,
no redistribution. Case scope is file and row, source revision is
pinned blob SHA256; plan digest binds ordered patch + initial doc.
Run direct decoder and recurrent FP32 decoder on separate databases
in each replay, reverse arm and case order in second process. The
independent X570 immutable interpreter must check all original
outcomes and source labels again. Include the original failure cases;
failed batch must never update current doc or advance current epoch.
No actual external effects or permission granted by the fixtures.

For each case initialize current (scope, source, epoch=0, document).
Start immutable job with request identity, full initial binding
and plan, staged document and cursor. Only admitted typed operations;
source/epoch/document and ordered plan must match at each transition.
Stage successful operations and record checked prestate, path,
observation identity and poststate digest; do not publish current
until all operations pass. A failure records terminal failed state
without publishing any staged document. Independent whole-patch
direct check in final settlement transaction, reread initial binding
under BEGIN IMMEDIATE. Successful settlement atomically increments
epoch even if content unchanged, updates current doc, inserts immutable
receipt. Exact identical replay returns historical receipt without
touching current state. Different plan/authority/scope/request binding
cannot reuse receipt or finalize; old job with no receipt held after
revision even if document unchanged. Local trusted SQLite/adapter,
not proof of cryptographic authority, arbitrary concurrent writers or
authorization.

For each eligible case exercise ordinary start, all steps, settle,
exact replay, and restart with same request id but mutated binding.
Separate stale experiment advances epoch+source with identical doc
after staging; hold old job, preserve current, no receipt. If job
failed already, ensure no receipt and same document. Mutation controls
on existing job: independently refresh digest for wrong epoch,
source, initial document, scope, plan, request identity; wrong cursor
or staged document before finalize via explicit proposed step/settle
request (not raw DB tampering). Compare full proposal against
trusted current job, current authority and plan before any write.

For actual abrupt exits, use lexicographically first successful
multistep source case (per independent oracle); launch one fresh
child per phase in fresh DB for stage before commit/after commit,
settlement before commit/after commit. Exit codes 71,72,73,74.
Reopen and resume, compare complete final document, receipt and staged
history against no-crash normal source case, exactly one receipt.
Also append an intentionally wrong root test to first successful
source case with a changed final document; synthetic failure must
retain original despite having persisted a changed staged prefix.
Wrong value is null unless actual final is null, then false.
Do not count synthetic failure as publisher result.

Two replay orders, canonical outcomes excl timings/arm labels must
agree between runs and arms; independent audit recomputes every
source plan, stage event, final publication/receipt and control
outcome from immutable reference, not shared runtime. Six gates:
(1) exact complete prior source cohort and normal outcomes;
(2) all staged/current/settlement receipts match, no partial publication
including synthetic failure; (3) all stale and malformed controls held;
(4) four actual crash exits/recoveries per arm and replay;
(5) exact replay/arm canonical digests; (6) <=180 s wall per replay.
Report whole CPU, child CPU, wall, peak RSS, staging/receipt count;
recurrent/direct arm times descriptive only (same fixture no claim of
fresh economic benefit). No paid resources or power measurement.
