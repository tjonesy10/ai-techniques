# Experimental modular runtime

[Persistent worker milestone](../docs/persistent-worker-milestone.md): [persistent_worker.py](persistent_worker.py) integrates typed goal/source observations, revision-aware decision routing, actual SQL, local receipts and transactional day recovery. See [X423 accelerated week](../runs/X423-dev-001/README.md). Deterministic reference only; text/model adapter and verified Rust integration follow.

The first reusable resource-authority component is [compute_credit.py](compute_credit.py). Its local SQLite state binds immutable registered jobs to an owning team, trusted fixed credit bound, attempts, worker receipts, and released results. Two team limits and one root limit are checked together in an immediate transaction before dispatch; a completed authoritative receipt can be recovered without new work. Use `reconcile` (default); `post` and `reserve` are explicit benchmark controls.

```python
from runtime.compute_credit import Job, initialize, submit
job = Job("draft-1", "A", "fixed payload", 2)
initialize("/tmp/new-budget.db", (6, 4, 4), [job])
receipt = submit("/tmp/new-budget.db", job)
```

This is a development component, not a general agent platform. The worker computes a deterministic digest solely to exercise durable transitions; its cost units are trusted synthetic upper bounds. A production adapter needs validated resource quotes (including failed attempts), explicit result semantics and independent validity checker, authenticated job authority and receipt, owner/lease state for same-job concurrency, goal epochs, cancellation and a real provider's reconciliation protocol. Never refund or retry ambiguous external work on this toy's assumptions. Budget accounting is not authorization for user-facing action. See [X56 protocol](../docs/compute-credit-proving-ground.md) and [results](../runs/X56-dev-001/README.md).

[typed_portfolio.py](typed_portfolio.py) now layers distinct graph-path, subset-witness and revision-aware memory adapters on X56. The resource authority's result is a durable work artifact, not a semantically accepted answer. A separate transaction checks the immutable task payload, answer witness, and current goal epoch before a semantic release. X57 demonstrates cheap-first wins on the easy-heavy mix but loses on the hard-heavy mix. See [X57 protocol](../docs/typed-portfolio-proving-ground.md) and [run](../runs/X57-dev-001/README.md). The trusted callback is part of the dispatcher's authority; it is not an untrusted plugin interface. Next integrate an actual model proposer and calibrate routing on independent data; retain separate checks and charge rejected proposals.

X58 integrates a locally trained distance regressor as a trusted path-proposal callback in the typed runtime. The registered payload binds the model hash; invalid outputs are rejected and exact fallback is available. [X58](../runs/X58-dev-001/README.md) finds exact search vastly faster on small structured grids, despite learned proposal improving greedy success; the simple exact solver should be chosen for this task. No weights, external provider or measured power claim.

[X59 step_budget.py](step_budget.py) adds an independent resumable search-operation authority: actual candidate checks, root/team caps, one pending permit per job, exact local receipt settlement, no credit refund after ambiguous death. [Run](../runs/X59-dev-001/README.md) compares whole-job and incremental permits; smaller chunks trade persistence overhead for recovery granularity. Not yet integrated with X57 typed releases; trusted policy and worker parameters, no external budget guarantee.

[X60 graph_schedule.py](graph_schedule.py) combines actual A-star expansion permits with immutable policy/input/checkpoint/epoch binding and atomic feasible-path release. FIFO, round-robin, shortest-first and adaptive scheduling use shared root/team limits. [Results](../runs/X60-dev-001/README.md) support simple shortest-first in hard workloads and round-robin in one faulted easy mix; no universal winner. Independent shortest-path audit is offline; trusted single dispatcher only.

## Evidence review board

[X128 evidence_board.py](evidence_board.py) is a local SQLite authority for text claims: immutable source identity, revision/goal state, separate model proposal and reviewed judgment, review credits, idempotent source requests and local publication receipts. A result may be currently unavailable, unreviewed, reviewed-insufficient, reviewed-decisive, or published; old publications remain in history but are not current. A retry returns its historic receipt, not fresh authorization. See [protocol](../docs/evidence-review-board-protocol.md) and [results](../runs/X128-dev-001/README.md).

```python
from runtime.evidence_board import initialize, dispatch, projection
from hashlib import sha256
h = lambda s: sha256(s.encode()).hexdigest()
db = "/tmp/fresh-evidence-board.sqlite"
initialize(db)
scope = dict(case="claim-1", goal=1, revision=1, expected=h("source text"))
dispatch(db, "observe-1", dict(op="observe", **scope,
         claim=h("example claim"), observed=h("source text")))
dispatch(db, "budget-1", dict(op="budget", stage=1, cap=1))
# Only a trusted independent reviewer adapter may submit this judgment.
dispatch(db, "review-1", dict(op="review", **scope, stage=1,
         verdict=1, reviewer="trusted-reviewer"))
dispatch(db, "publish-1", dict(op="publish", **scope))
print(projection(db))
```

The caller must verify actual source bytes and authenticate the reviewer before dispatch. The prototype stores checksums and receipt digests; it is not an authentication boundary or raw-text archive. Source retrieval and user-facing publishing require separately authorized adapters. This local runtime does not send messages.

[X129 async_review.py](async_review.py) extends the same board with a separate dispatch budget and durable reviewer-group tickets. Dispatch reserves credit permanently even when a late result is stale. The adapter only allows trusted receipt completion, not direct review/publish calls; one- and two-group unanimous policies both check source, goal and revision. An agreement is still an imperfect semantic judgment. See [protocol](../docs/async-review-authority-protocol.md) and [results](../runs/X129-dev-001/README.md). Reviewer identity and return channel must be authenticated by a production adapter. No actual human work or remote effect is initiated.

[X131 evidence_archive.py](evidence_archive.py) wraps the trusted async review authority in an atomic original-byte and full event-envelope archive. Observation hashes are computed from supplied bytes, not trusted caller-provided digests; absent and empty are distinct. Altering bound provenance under the same event ID is rejected. Every attempted operation is journaled, but only a first approved transition produces authority effects. `replay(source, target)` reconstructs a fresh database solely from validated archived objects and events. See [protocol](../docs/source-byte-archive-protocol.md) and [results](../runs/X131-dev-001/README.md). The compact inline archive baseline was physically smaller for short objects; content addressing is useful for integrity and identity, not universally lower cost. Preserve exact evidence and validated replay independent of encoding choice.

[X132 evidence_workbench.py](evidence_workbench.py) adds the local read-only CLI for summary, reviewer inbox, current case, history and scoped source text. Run `python -m runtime.evidence_workbench OUT/archive.db inbox` on an X131 archive; see [usage and results](../runs/X132-dev-001/README.md). All current/historical scopes and inbox authority validated; source corruption held, original archive unchanged. Explicit historical flags and opt-in text retrieval keep missing current evidence from inheriting old bytes.

## Source-grounded advisory planning

[X133 dependency_repair.py](dependency_repair.py) maps a fixed set of actual package-release metadata to constraints and minimum-change compatible inventories. API bytes and wheel metadata are separately hashed; candidate drafts require an independent outcome audit before being presented as verified. Its [run](../runs/X133-heldout-001/README.md) checks 216 synthetic repair goals against selected real wheel metadata. All match the independent optimum; no installation, security or general resolver claim. The planner reads local files only and does not execute any package. Next integrate advisory plans and evidence relationships with the durable board.

[X134 repair_revalidation.py](repair_revalidation.py) scopes a trusted verified plan by source hash, goal, old lock, Python, allowed options and objective. Reuse optimum only after monotone option restrictions; a current feasible plan can be suboptimal after expansion. [X134](../runs/X134-dev-001/README.md) preserves all 1,728 exact states including 72 infeasible, saves 37.15% solver invocations but just 4.48% primary wall time; feasibility-only reuse has 156 suboptimal states. Scope hash is not authentication; actual source/goal authority must revalidate before publication.

[X135 repair_advisory.py](repair_advisory.py) connects actual release source metadata, independently checked scoped drafts, compressed byte archive and asynchronous review. [Run](../runs/X135-dev-001/README.md) verifies 432 scopes with 56 late reviews held, 49 current plans and five unavailable sources, byte-exact restoration and two actual child exits. Local CLI shows explicitly historical or current advisory plan. The prior proof receipt is trusted only if its digest matches the committed passing independent check; this is still a local adapter, not authentication or actual installation.

## Uncertain dialogue state projection

[observation_projection.py](observation_projection.py) provides a small typed projection for known literals, explicitly known absence, unknown slots, source-origin metadata and separately supplied trusted mutation/no-change adjudication. X295 [frozen protocol](../docs/sgd-long-horizon-state.md) tests six policies on full fresh single-service dialogues; the oracle scope is diagnostic only, not a production verifier. No run yet.
