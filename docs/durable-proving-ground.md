# Durable work: crash consistency development test (X08)

Question: does a checkpoint alone guarantee an effect occurs exactly once after interruption? Does it save work relative to a simpler idempotent replay?

## Frozen design

All operations are synthetic local database writes; no real messages, reservations or external actions. Three ordered steps and 12 public development cases in [dev-v1.json](../benchmarks/durable/dev-v1.json). Start a new Python process for every attempt and a new pair of SQLite databases for every policy/case. Each fault exits the worker abruptly (exit 97) either before committing an effect, after committing it but before updating the local checkpoint, or after the checkpoint boundary. Two cases inject two consecutive process deaths. A fault list is consumed by the harness, not by the worker; no hidden future fault is passed to it. Each run has at most three attempts, with a five-second timeout per attempt. No paid services.

Compare four variants of the very same three-step procedure:

- Volatile replay: start at step zero on every process start; append each effect.
- Checkpoint only: resume from durable local step number; append each effect.
- Keyed replay: restart at zero; destination atomically adopts a matching prior receipt keyed by step, rejecting a conflicting payload.
- Keyed checkpoint: combine receipt adoption and local checkpoint.

Destination call records count both applied and adopted operations. A checkpoint boundary in replay variants is a no-op. The worker does not read the case's expected outcome; the harness independently reads the destination's committed effects and checks their exact ordered sequence and multiplicity, plus successful exit and that every prescribed fault actually fired. Completion alone is insufficient. Negative controls: false completion, missing, duplicate, wrong payload, out-of-order effects, and unfired fault. Run each policy/case once. Primary metric: accepted cases out of 12. Secondary: duplicates (extra occurrences of a step), total calls, total process launches. Report all outcomes. Power intentionally unmeasured.

Predictions before execution: both keyed policies pass all 12 cases; checkpoint-only fails at least the after-effect cases; keyed checkpoint makes fewer destination calls than keyed replay on interrupted cases. Clean cases should pass across all policies. Disconfirm if any prediction fails. Stop on a false-accepting judge or unintended side effect. This is a development test, not independent holdout, model benchmark, proof of general exactly-once semantics, or evidence of long-duration work. SQLite models a cooperating destination; real services may lack atomic idempotency, reliable readback, or a stable action key. No concurrency, expired receipt, changed authorization, payload drift, disk failure or network partition is covered.

Run `python3 benchmarks/durable/evaluate.py --out runs/X08-dev-001/report.json` from repo root. The implementation and evaluator are written by the same contributor; test acceptance against direct database state, not claims from the worker. Future work must add different tasks, reconciliation for unknown external outcomes, authorization changes, and separately authored fixtures before X04 can be judged.

## Development result (2026-12-25 UTC)

[Actual report](../runs/X08-dev-001/report.json) records all 48 trials and 100 worker launches. All six judge controls rejected. Volatile replay accepted 2/12 (20 duplicate effects), checkpoint-only 7/12 (6 duplicates), keyed replay 12/12 (0 duplicates, 56 calls), keyed checkpoint 12/12 (0 duplicates, 42 calls). The 25% call reduction is on this fixture, not a timing or energy improvement. Both keyed methods have equal correctness here; replay is the simpler credible baseline. All clean cases passed. A separate unit test rejects a conflicting receipt rather than updating it. In a real external action, a durable intent and reconciliation are still needed when no atomic keyed action or trustworthy readback exists; escalation or abstention must win over a duplicate. Next test should cover changed requirement/permission, unknown outcome, and stale receipts. No models involved.
