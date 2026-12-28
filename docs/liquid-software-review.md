# Liquid software: stable contracts, replaceable implementations

Reviewed 2026-12-28. Georgios Konstantopoulos, [The Dawn of Liquid Software, Paradigm](https://www.paradigm.xyz/writing/liquid-software), and [author's Dec 17 thread](https://threadreaderapp.com/thread/2133596759859327200.html). The article URL was inaccessible; the author's seven-post thread was readable. This is a design thesis, not a demonstrated end-to-end replacement for software engineering.

## Source thesis and implications

The author anticipates frequent agent-driven code changes as generation becomes cheaper. He argues for stable design constraints and correctness specifications, independent evaluation to prevent metric gaming, reusable verified properties rather than only shared implementations, and staged replacement behind a service boundary. Stateful migration is explicitly an open concern. The thread does not establish near-zero total change cost, formal verification of arbitrary code, or evidence that rewriting dependencies beats maintaining mature libraries.

**Lab interpretation:** build an environment in which implementations can be disposable but business intent, authority, state and evidence are durable. A language model's output is a candidate, not a deployment decision. This extends the [verified compound runtime](verified-compound-ai-spec.md) and [software factory](software-factory-operating-model.md) without requiring a new inference engine.

| Stable/controlled layer | Replaceable candidate layer |
|---|---|
| Versioned domain contracts, pre/postconditions and invariants | Alternative service algorithms, generated adapters and UI views |
| Policy/grants, trusted evaluator, hidden checks, resource caps | Model selection, routing, retrieval, prompts and proposed workflows |
| Canonical event history, schema versions, migration/recovery contracts | Derived indexes, materialized projections and implementation-specific caches |
| Release authority, immutable artifact identity, evidence ledger | Independently built artifacts in isolated workspaces |

The stable layer can evolve through a separate explicitly authorized change process; it is not an uneditable initial specification. Changes in requirements invalidate affected equivalence claims. Specify semantic properties before optimizing incidental metrics. Formal proofs cover precisely their assumptions; tests, release telemetry and independent review cover residual risks.

## First controlled experiment (proposal, not a completed run)

Start with a read-only projection/query over synthetic, revisioned business records rather than arbitrary rewriting of real enterprise code. Establish an independently authored executable reference and sealed input/output contract (including malformed data, access scopes, superseded revisions, and deterministic rounding). Pin source data, policy, oracle, code and budgets. Test four matched arms:

1. Keep the current reference implementation.
2. Accept candidate patches using ordinary public unit tests.
3. Generate replacement implementations against the same immutable contract, with independent held-out semantic and security checks.
4. Use arm 3 plus a bounded shadow comparison and controlled version switch, including interruption/restart and rollback.

Compare accepted correct answers, false acceptance, correctness regressions, change lead time, aggregate proposal + verification CPU/time, artifact/storage footprint, and any human-review minutes. Preserve rejected candidates and count their cost. Inject attempts to change the evaluator, skip validation, reuse stale state, and satisfy public examples while breaking held-out cases. Require zero unauthorized reads and zero semantic false releases in the frozen cohort; allow a safe hold when unknown. Include negative mutations proving that the independent checker detects deliberate violations. No external actions or live deployment.

Advance from pure read-only implementations to stateful migration only after passing. For stateful systems, independently verify transition and data-conservation invariants, migration completeness, concurrency fencing, and idempotent reconciliation. Shadow traffic must be sanitized or authorized and must not duplicate writes. Reverting code is not equivalent to undoing external effects. Use a reference fallback only when authorized and compatible with state revisions. Security-sensitive dependencies remain pinned; rewrite only with a measured need and equivalent assurance, not because code is cheap.

## Research opportunity

A Rust control plane and Lean semantics become a reusable foundation for controlled implementation replacement. The durable unit of reuse could be a **contract package**: typed interface, reference semantics, invariants, proof obligations and conformance suite plus cost limits. A proof checker or trusted evaluator can reject proposed rewrites from any implementation language. Require the actual artifact evaluated to equal the artifact released, and verify current authority at the release boundary. The value proposition is less expensive reliable change, not simply more code generated.

## External fixture packaging precedent

[Bowtie](https://json-schema.org/blog/posts/bowtie-intro) exposes a stable dialect-specific adapter for implementations of JSON Schema. Its [implementation protocol](https://docs.bowtie.report/en/stable/implementers/) is a precedent for keeping the contract and fixture runner outside every replaceable candidate.

For the replacement checker, calibrate on the public [JSON Schema Test Suite commit 5010d02](https://github.com/json-schema-org/JSON-Schema-Test-Suite/tree/5010d028b8ad1ae1cce4ee85e495730cd38f374a/validation/tests): Draft 2020-12 required, const, conditional and additional-properties fixtures. Freeze the exact fixture groups, dialect and two implementations; expose only schema/instance to the candidate, retain the expected verdict in the runner, and separate unsupported cases, execution errors and incorrect results. Always-valid and inverted-verdict negative controls must be detected. Public regression cases are a harness calibration, not a blinded model benchmark or proof of private business behavior. Follow with independently authored held-out business cases under the same candidate interface; certificate/receipt checks still require separate stateful verification.
