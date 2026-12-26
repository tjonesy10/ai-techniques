# Observation, interpretation, and commitment: a composable world-model boundary

## Decision from the evidence so far

Do not make one memory store or language model responsible for all three of the following: faithfully retaining source observations, interpreting those observations in the task's terms, and verifying a consequential commitment. Their correctness conditions differ. Keep separate typed, revision-linked records and allow inexpensive mechanisms to handle exact work while uncertain extraction or scope resolution can be delegated to a model or reviewer.

This is a proposed architecture, not a demonstrated end-to-end agent. The cited experiments each test a restricted component of it.

| Layer | Record and invariant | What is not implied |
|---|---|---|
| Observation | Immutable source digest, ordinal, exact visible member and extraction scope; raw material stored under access policy; distinguish complete object, terminated prefix fact, missing, ambiguous, rejected | Publisher transcript proves delivery, model attention, or source truth |
| Interpretation | Candidate semantic claim with exact source span(s), entity, measured quantity, population/share, value and unit/scale, effective interval, version and explicit missing dimensions | Exact value appears in source, therefore it has the intended meaning |
| Commitment | Action/obligation ID, required scope and authority, first-publication and deadline semantics, version and idempotency key; append attempts and amendments rather than replacing originals | Sending a request, a visible response ID, current correct answer or local end-state proves fulfillment |
| Outcome | Independently validated evidence linked to the exact commitment and resulting revision; distinguish observed receipt, confirmed outcome, and unresolved external state | An agent's grade, confident summary, or acknowledgement alone establishes successful work |

Key design principle: an interpretation never overwrites its observation, and a correction never overwrites an earlier commitment. Current correct state and historical first release are different queries. A source prefix member can be useful even when the rest of a response is unknown; it must retain the prefix evidence label. Uncertainty and permissions remain available at every transition.

## Why these boundaries matter

- [X170](../runs/X170-heldout-001/README.md): even with privileged gold source context, exact arithmetic plus numeric membership accepted 1,057/1,076 different in-source operand substitutions. Numeric correctness and a cited page are insufficient.
- [X190](../runs/X190-heldout-001/README.md): a joint source-cell ranker transferred weakly across table domains, despite most gold operands appearing in the candidate set. Selection is not retrieval.
- [X228](../runs/X228-dev-001/README.md): mock endpoint epoch verification and idempotent receipts prevented stale, duplicate and false-completion effects that preflight checking alone did not prevent. This was an actual process-exit experiment with local mock services, not live production verification.
- [X231](../runs/X231-dev-001/README.md): lossless incremental communication receipts cut snapshot storage substantially; the retained evidence still does not imply understanding.
- [X234](../runs/X234-heldout-001/README.md): conservative prefix recovery transferred to disjoint source tasks (66→120 strict observable exposures of 164), not evidence that an agent understood all 120.
- [X235](../runs/X235-retrospective-001/README.md): recovered coverage improved task-score ranking within paired source tasks, but missed the registered adoption threshold. Source-reported scores are not independent task verification.
- [X237](../runs/X237-dev-001/README.md): 515 additional complete prefix result-ID observations, with 4,449 exact controlled prefixes. A visible ID is not a validated remote receipt.
- [X238](../runs/X238-heldout-001/README.md): visible IDs on every scoped send did not rescue a narrow semantic extractor (5/21 tuples).
- [X239](../runs/X239-dev-001/README.md): every correct tuple amount was in the enumerated numeric pool; frozen NLI assigned roles poorly (5/21 vs cheap first-two 16/21). Richer inference is not automatically useful.
- [X240](../runs/X240-heldout-001/README.md): explicit role binding improved fresh same-task transfer to 21/24, but one wrong quantity mixed contract total with the household share. A 95.45% precision result is not permission to release unchecked.

## Minimal implementation contract

Start with portable records, no compulsory graph database, model family, or agent framework.

```text
Observation {source_revision, source_ordinal, span, visible_bytes_digest, completeness, observed_at}
CandidateQuantity {evidence_ids, entity_ref, quantity_kind, population_scope, numeric_value,
                   unit, effective_interval, role, extraction_method, missing_dimensions}
QuantityRequest {entity_ref, quantity_kind, population_scope, unit, effective_interval, role}
BindingCheck {candidate_id, request_id, verified_dimensions, conflicting_dimensions,
              unresolved_dimensions, verifier_version, decision}
Commitment {goal_revision, request_id, approved_candidate_id, authority, deadline,
            idempotency_key, first_attempt, amendments, evidence_ids}
OutcomeCheck {commitment_id, endpoint_revision, receipt, result, verification_scope, checked_at}
```

A verifier may check exact identity, units, time, revision, evidence boundary, and independently interpreted quantity scope. Equality of the value or validity of arithmetic does not fill an unidentified dimension. A missing scope, contradictory spans, or stale authorization produces a typed hold/clarification, not a guessed default. The project's exact-state machinery can make these checks durable across process exits and corrections, while a neural model is free to propose alternate interpretations.

## Next bounded experiments

1. Build a **scope-qualified quantity verifier** on independently labelled source spans. Include population/subtotal, actual vs forecast, currency/scale, effective period, entity/role, and explicitly missing scope. Compare membership + arithmetic, role-only, full typed scope. Use paired wrong-but-in-source values and wrong scope with the same numeric value. Exact calculation is downstream. Model or rules may propose, not authorize.
2. Choose a fresh dataset or label split distinct from X170/X190/X238/X240. A public-source corpus with annotated text quantities and explicit entity/measurement qualifiers is preferable to another one-task email format variant. Document license, sampling, prior coverage, and independent labels before reading test outcomes. If unavailable, use the same source only as development and explicitly report that limitation.
3. Integrate the winner with the existing revision-aware outbox and receipt checker, separating first publication, later corrections, and endpoint confirmation. Counterfactual paired hold/release tests must include time-of-check/time-of-effect changes.
4. Measure independently accepted useful commitments per CPU-second, memory bytes, review/clarification units, and source acquisition; charge failures and verification. No actual power or production action measurement at this stage.

This contract should keep world-model research grounded in task-specific semantics while separating cheap exact state handling from the harder open problem of interpreting unfamiliar observations.
