# Experimental modular runtime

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
