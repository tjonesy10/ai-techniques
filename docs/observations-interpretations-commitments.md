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

- [X241](../runs/X241-heldout-001/README.md): in independently annotated scientific text, with gold candidate spans supplied, a 323 KB logistic linker improved pair F1 from 72.79% to 80.48%. At 0.9 it still accepted 38 wrong links (93.45% precision); a ten-article nonoverlap slice also missed the precision target. Better linking is not verified scope.
- [X242](../runs/X242-heldout-001/README.md): article-disjoint fitting/calibration on 48/15 articles selected 0.95 for links, but on 14 trial articles precision fell to 93.21% and recall was 37.39%. The whole-set calibration selected abstain-all; fixed 0.9 exact-set confidence released 75 anchors, 15 wrong. The score for a single link does not certify completeness.

- [X243](../runs/X243-heldout-001/README.md): public structured facts and explicitly supplied six-role inventory. Complete-scope checking rejected all 353 invalid proposals while retaining all31 complete requests; exact-link checking still admitted65 invalid proposals. This certifies the declared inventory, not its truth or free-text interpretation.
- [X244](../runs/X244-dev-001/README.md): authenticated source projections reproduced the full 384-decision vector in all repeated checks with 90% lower answering-worker peak RSS. The full builder and independent auditor are still required; the trusted registry root cannot be provided by the untrusted candidate.
- [X245](../runs/X245-dev-001/README.md): at actual local process-exit cuts, a scoped current digest retained140 valid publications without stale effects, where a global epoch unnecessarily held62 and cached approval produced194 stale effects.
- [X246](../runs/X246-dev-001/README.md): retrospective coherent latest-accession contract correctly held missing roles (68 complete/28 incomplete), unlike cached, mixed-accession and latest-complete substitutions. Same numeric values frequently survived a real accession change; semantic scope and revision cannot be inferred from equality.
- [X247](../runs/X247-dev-001/README.md): the integrated independently attested source→current/history lifecycle persisted all96 cutoff states under11 schedules. Current holds did not delete previously valid receipts, and old receipts did not authorize current work. This is an exact local subsystem, not a full natural-language agent.

- [X248](../runs/X248-heldout-001/README.md): a new author-labelled temporal-ambiguity benchmark yielded70.11% held-out classification accuracy for a 470KB combined text specialist, but 265 wrong routes at its ordinary decision threshold. Neither calibration-selected policy could release any question at the registered precision/coverage gate. Detection alone cannot resolve intended cutoff or authority; use explicit alternatives or clarification, then exact source verification.

- [X249–X250](../runs/X249-heldout-001/README.md): clarifying and actually using the reply are distinct capabilities. Full concatenated clarification hit zero disjoint pairs; polarity-aware focus hit12/52. A learned ranker did not improve paired top1 on separate validation. Even correct intent-conditioned retrieval does not certify the answer.
- [X251](../runs/X251-heldout-001/README.md): question-only in-domain detector beat source-augmented balanced accuracy (82.36% vs82.03%), while both admitted wrong routes. Cross-domain calibration precision fell96.35%→82.04%. Keep uncertainty explicit and bind the actual clarification reply to exact scope before verification.

- [X252](../runs/X252-heldout-001/README.md): actual reply plus the immediate pending question matched all120 known lexical year sets; latest earlier mention matched13, full history61. Five unscorable targets were still routed. Bind a reply to the specific pending question, not an arbitrary context window; verify source and remaining roles separately.

- [X253](../runs/X253-heldout-001/README.md): direct numeric cell retrieval benefited from the pending-question binding (65/85 eligible vs61 current-only); strict source guard retained53 correct and3 wrong known, but another127 outputs had unknown applicability. Applicability of the executor is a separate contract, not established by source membership.

- [X254](../runs/X254-dev-001/README.md): calibration for whole executor applicability declined from12/13 supported to9/12, retaining9/53 correct strict proposals. Unknown routes fell127→2, but the adoption gate failed. Explicit task-type and operation contract remains necessary; the source-aware classifier is a proposal, not a verifier.

## Minimal implementation contract

Start with portable records, no compulsory graph database, model family, or agent framework.

```text
Observation {source_revision, source_ordinal, span, visible_bytes_digest, completeness, observed_at}
CandidateQuantity {evidence_ids, entity_ref, quantity_kind, population_scope, numeric_value,
                   unit, effective_interval, role, extraction_method, missing_dimensions}
QuantityRequest {entity_ref, quantity_kind, population_scope, unit, effective_interval, role}
BindingCheck {candidate_id, request_id, verified_dimensions, conflicting_dimensions,
              unresolved_dimensions, verifier_version, decision}
ScopeSet {request_id, proposed_link_ids, required_dimensions, optional_dimensions,
          known_missing_dimensions, unresolved_conflicts, source_revision}
CompletenessCheck {scope_set_id, inventory_boundary, independently_verified_dimensions,
                   unknown_dimensions, coverage_status, verifier_version}
Commitment {goal_revision, request_id, approved_candidate_id, authority, deadline,
            idempotency_key, first_attempt, amendments, evidence_ids}
OutcomeCheck {commitment_id, endpoint_revision, receipt, result, verification_scope, checked_at}
ScopeProjection {stable_task_key, request_mode, source_cutoff, inventory_digest,
                 envelope_digest, independently_attested_registry_root}
CurrentScope {stable_task_key, generation, active_digest, completeness_status}
PublicationReceipt {stable_task_key, evidence_digest, first_generation, trusted_root,
                    request_id, historical_status}
```

A verifier may check exact identity, units, time, revision, evidence boundary, and independently interpreted quantity scope. Equality of the value or validity of arithmetic does not fill an unidentified dimension. A missing scope, contradictory spans, or stale authorization produces a typed hold/clarification, not a guessed default. The project's exact-state machinery can make these checks durable across process exits and corrections, while a neural model is free to propose alternate interpretations.

A pair-level binding check is distinct from a full-scope completeness check. A complete set requires a declared inventory boundary (e.g. signed structured form, finite API response or explicit query contract) and evidence that its required dimensions are present and independently verified. An open narrative is not a closed inventory merely because every candidate has a high score. Represent absent, explicitly not applicable, not yet observed and conflicting differently. With incomplete coverage, preserve partial verified links for reversible assistance but do not mark the commitment complete. An abstaining policy has undefined release precision if it releases nothing.

The stable task key identifies the continuing question, independently of the exact evidence accession or cutoff. Registry roots establish the authenticated projection; current leaf identity and completeness establish release eligibility. Apply the active-leaf check and idempotent publication atomically, not via a cached preflight. Retain historical receipts by evidence digest without treating them as current authorization. A new cutoff can either reuse an unchanged attested leaf, require a new publication, or hold for missing scope. This is a task-specific choice: a pinned accession, latest as-of accession, and most recent complete accession are distinct requested semantics.

## Next bounded experiments

1. X243–X247 completed the supplied typed closed-inventory and durable authority pilots. Next independently evaluate **request interpretation** before choosing a source scope: accession-pinned, latest-as-of, most recent complete, role-specific independent observations, or explicitly unresolved. Freeze a genuinely new labelled text set with a separate adjudicator before scoring. Include ambiguous references, missing cutoffs, and counterfactual prompts where numerical equality cannot distinguish scope; compare inexpensive rules, learned proposals and clarification. Keep exact calculation and publication downstream.
2. Extend the independent source test to a different closed inventory and source shape, including genuine not-applicable versus missing, conflicts, unit/scale, and authority changes, not only filing cutoffs. Test cross-source transfer without relabeling development data as holdout.
3. For open narrative requests without a declared complete inventory, return partial verified observations and an explicit clarification route instead of certifying completeness. Measure whether targeted clarification improves jointly correct outcome coverage on held-out tasks.
4. Measure independently accepted useful commitments per CPU-second, memory bytes, review/clarification units, and source acquisition; charge failures and verification. No actual power or production action measurement at this stage.

This contract should keep world-model research grounded in task-specific semantics while separating cheap exact state handling from the harder open problem of interpreting unfamiliar observations.
