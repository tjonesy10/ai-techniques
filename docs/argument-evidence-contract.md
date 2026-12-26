# A decision contract for agents that know when to ask

The problem is not whether an assistant can emit ASK or ACT. It is whether every action-critical argument is uniquely identified, current, permitted, and recoverable from evidence. An incomplete request is one where two or more legal interpretations would produce materially different effects. A request can be vague in wording but complete in context; a fluent, seemingly specific request can be incomplete.

This is a candidate domain contract, not a demonstrated general-purpose parser. It follows the empirical failures in [X151](../runs/X151-heldout-001/README.md) and [X152](../runs/X152-heldout-001/README.md). The latter found that a contextual classifier could achieve 111/114 correct asks by serving only 9/114 valid acts. More conservative is not necessarily more useful. [EpiSEM-Bench, MultiVerse, and AvaBench](agent-evidence-recovery-and-completion.md) independently motivate omission recovery, user consultation, process compliance and first-commitment checks.

## State and interfaces

A proposed action has five independent dimensions:

| Object | Contents |
|---|---|
| Intent | Operation plus candidate referent IDs; original request span; distinct absent/ambiguous statuses |
| Argument | Typed value, alternatives, source ID and exact evidence span or structured field, observation revision, normalization rule |
| Evidence | Source availability and authority, effective time, version, conflict status, permitted read-only checks and schema defaults |
| Effect | Preconditions, predicted state transition, materially equivalent alternatives, state/version and authorization scopes |
| Decision | Act-ready, recover-evidence, ask-specific, unsupported, conflict, denied; reason, missing field(s), permitted next operation |

Represent unresolved identity separately from missing action-critical arguments. Represent missing evidence separately from contradiction. A denied action has clear intent but insufficient authority; don't ask the person to clarify intent when the real issue is permission. Never silently substitute an eligible item for a blocked requested item.

## Verifier boundary

1. Generate candidate intents (lexical, embedding, model, or typed input). Retrieve candidates **before** authority filtering.
2. Identify schema and required arguments for each viable intent. Derive candidate values from user text, authorized context and sources; retain evidence with each value. Consult explicit schema defaults and check whether a read-only lookup is permitted.
3. Resolve exact facts with a symbolic engine. Keep contradictory or unknown values as distinct states. Only deterministic normalization and independently validated semantic bindings may satisfy a hard evidence gate.
4. Enumerate or symbolically represent legal assignments, bounded by budget. Compare consequences, not merely value strings. If multiple assignments differ materially, ask the smallest specific missing question. If assignments are equivalent and policy allows, use the deterministic canonical choice. If search is incomplete, mark unknown rather than invent singleton status.
5. Preserve intent separately from feasibility. Validate current world version and authority at action commit; use replayable receipt/idempotency key. In a read-only planning stage produce a proposed action, never an external effect.
6. After outcome, record the correction, validation and task result, distinguish belief from fact, and evaluate any proposed reusable rule on a new held-out suite before promotion.

An exact verifier is only exact over its typed inputs and model of consequences. A false or missing semantic binding is outside that guarantee. The user-visible clarification should name the concrete missing value or conflict, not just "can you clarify?"

## Experiment progression

- **Typed control:** hidden possible worlds, reversible or equivalent effects, conflicting revisions, missing read-only results, explicit/implicit defaults, blocked vs absent targets, multiple candidate names, concurrent changes. Require correct missing slot and evidence path as well as ask/act, score all counterfactual effects and final completion; use independently generated oracle, deliberate bad evidence spans and stale receipts.
- **Text bridge:** freeze same domain schemas and test natural-language variants. Compare target-only and full-context model, model extracting candidate bindings, normalized lexical lookup, and extraction + exact consequence verifier. The verifier's correct decisions with privileged typed bindings are an upper bound, not a fair unprivileged baseline. Track errors separately at extraction, evidence and release.
- **External trajectory:** MuddleBench matched request quadruples or other properly pinned public tool tasks. Split by base task; keep oracle inaccessible to candidate; score answer to clarifying question, subsequent completion and wrong effects. Use static simulated data; no external tools on actual users.
- **Durable integration:** task board with recover/ask/act/reject state, budget-aware retry and source version revalidation, explicit waiting/deadline and handoff. Simulate delayed answers and changes while waiting; replay from durable receipts. Measure useful completions and human burden, not only classification.

Do not train on answer-key serialization or use editing operators as input. Do not count an appropriate hold as a correct intended-target identification. Don't equate a legal-looking action with an intended or authorized action. Track coverage, correct action rate, correct missing-value question rate, unnecessary questions, wrong releases, and end-to-end successful tasks per computation and review minute. Preserve all failure strata.

## Connections to the research agenda

The contract is compositional: a language model proposes meaning; embeddings suggest retrieval; probabilistic belief reports uncertainty; symbolic/relational tools compute exact constraints and effects; a decision model prioritizes evidence recovery, clarification, planning or escalation; authority and persistence remain separate. A shared state can coordinate multiple agent groups without assuming their agreement creates truth. Memory compression, offload and adaptive neural computation can optimize these pieces without becoming authorization mechanisms.
