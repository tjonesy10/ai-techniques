# Experimental modular runtime

The first reusable resource-authority component is [compute_credit.py](compute_credit.py). Its local SQLite state binds immutable registered jobs to an owning team, trusted fixed credit bound, attempts, worker receipts, and released results. Two team limits and one root limit are checked together in an immediate transaction before dispatch; a completed authoritative receipt can be recovered without new work. Use `reconcile` (default); `post` and `reserve` are explicit benchmark controls.

```python
from runtime.compute_credit import Job, initialize, submit
job = Job("draft-1", "A", "fixed payload", 2)
initialize("/tmp/new-budget.db", (6, 4, 4), [job])
receipt = submit("/tmp/new-budget.db", job)
```

This is a development component, not a general agent platform. The worker computes a deterministic digest solely to exercise durable transitions; its cost units are trusted synthetic upper bounds. A production adapter needs validated resource quotes (including failed attempts), explicit result semantics and independent validity checker, authenticated job authority and receipt, owner/lease state for same-job concurrency, goal epochs, cancellation and a real provider's reconciliation protocol. Never refund or retry ambiguous external work on this toy's assumptions. Budget accounting is not authorization for user-facing action. See [X56 protocol](../docs/compute-credit-proving-ground.md) and [results](../runs/X56-dev-001/README.md).

Next integration test: typed task types with separate deterministic solver and model-proposal adapters; exact evidence checker and separate publication authorization; use the common resource authority for model/tool attempts. Track per-adapter quality and complete resource boundaries before choosing architecture.
