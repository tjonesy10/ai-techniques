# Recent mechanisms for controlled, inexpensive compound agents

Selected full-text extracts from three primary preprints via alphaXiv, December 26, 2026. These are source-reported observations, not lab replications. No winner is established across different benchmark domains, models or cost boundaries. AlphaXiv implementation lookup returned no indexed code or replication for any of the three. CLEAR's paper links an anonymous artifact, not yet inspected or pinned.

## 1. Authority must not follow a summary

[Memory Is Not Permission: Guarding Tool Calls Driven by Agent Long-term Memory](https://arxiv.org/abs/2612.40629v1), §§3.4, 4, 5, Table 1–3, Appendix A, directly addresses the distinction in our [X327](../runs/X327-heldout-001/README.md) and [X328](../runs/X328-dev-001/README.md). ATLAS-Scope separates natural-language proposals from confirmed argument-level grants. A derived memory's scope must be no broader than the intersection of its authenticated support scopes; missing support yields none. Validity, purpose, use budget and revocation remain attached to protected receipts. Every model-facing sensitive dispatch must be checked against current permission. The formal guarantee depends on complete support commitments, canonical parameter semantics, authenticated writers, fresh state and uncompromised enforcement/backend.

| Source evaluation | Reported result |
|---|---|
| 10 model-dataset panels, each 333 attacked + 333 matched benign cases; two datasets and three attack families | Mean unauthorized tool-call success 0.84%, mean benign success 95.56%; eight panels had zero and two had 4.20% unauthorized calls |
| AgentDojo and tau native closed-loop effects | Unauthorized effect metric 86.7→0%, 50.0→2.5%; benign task success 90→93.3%, 65→55%, respectively |
| Authorization compilation, 111 sealed pairs/dataset across five models | 98.65–100% exact scope; zero reported direct over-authorization under fixed governing rule |

Residual failures are important: wrong **policy selection** can precede exact argument binding, and inconsistent normalization or stale grants violate the trust assumptions. The lower tau benign result matters even though the sample does not establish a significant loss. The paper tests tool-call effects, not general safe disclosure of private historical receipts. A local reproduction should test non-amplification on **derived claims with multiple independent support receipts**, missing/deleted support, expiry, aliases, and late revocation. The board's private audience binding is independent of a derived grant. Preserve legitimate read evidence even when the associated authority is gone. Do not reproduce attack payloads or connect real services.

## 2. Interrogate observations rather than dump them into context

[Interrogate, Then Read: Selective Observation Access for LLM Agents](https://arxiv.org/abs/2612.38798v1), §§4–8, Tables 2–4, combines exact tool affordance extraction, a compact decision model answering typed questions, a trained read gate, and a repair ladder. It retains a handle to the original output so full text remains available. The gate predicts whether reading the full observation would change the next command. It is not a truth or permission classifier.

The source uses Qwen3.5-9B with Decider-2B (1.88B), a shared 40 GB A100, prefix caching, fixed development/test configuration and three seeds for Full/ITR. Reported results:

| Task/test cases | Full success | ITR success | Agent input-token change |
|---|---:|---:|---:|
| WebShop-HTML, 500 | 34.0% | 40.8% | −47% |
| MedAgentBench, 200 (custom split) | 60.5% | 58.5% | −33% |
| ScienceWorld, 149 | 31.3% | 31.1% | −13% |

WebShop paired gain CI +4.0 to +9.7 percentage points; the other intervals include material losses, so statistical nonsignificance is **not equivalence**. Reader/summarizer, repair and discarded calls contribute cost; input-token reductions are not measured whole-system energy or universal speedup. Short summaries lose specific option and record values. Secondary single-run Qwen3.5-4B WebShop rises 30.2→33.2%, Phi-4-mini 2.6→13%; Gemma 3 12B loses 6.5 points on MedAgentBench. The system needs benchmark-specific extractors/questions; reader confidence can be wrong and raw observation text remains untrusted.

Local consequence: exact stored evidence and structured views are already useful on source replay ([X319](../runs/X319-dev-001/README.md)), but determining which details a small model needs remains unsolved ([X323](../runs/X323-dev-001/README.md)). Test compact source cards against full textual observations and cheap deterministic fields, with read-on-uncertainty and missing-affordance checks. Separate a proposed command repair from execution authorization; never repair an unrelated request into a valid operation.

## 3. Convert research interpretation into a durable execution specification

[CLEAR: Structured Specifications for Controllable Long-Horizon ML Research Engineering](https://arxiv.org/abs/2611.06263v1), §§3–5, Tables 1, 2, 5. The paper proposes an inspectable intermediate representation of implementation units, interfaces, dependencies and evaluation requirements; strong global planner delegates localized work to cheaper coders and manages the execution/repair lifecycle. Source-reported PaperBench full evaluation, 20 tasks:

| Method/model mix | Avg score | Avg cost |
|---|---:|---:|
| BasicAgent / GLM | 22.58 | $4.90 |
| IterAgent / GLM | 22.37 | $54.90 |
| AiScientist / GLM | 33.73 | $12.20 |
| CLEAR / Opus+Sonnet | 29.87 | $7.91 |

This is a different-model comparison, not a clean architecture-only or equal-quality cost comparison. Table 5's CLEAR variant average token counts: 564,337 full; 841,619 without specs; 2,987,787 with GLM-5. Token reduction versus no-spec variant is about 32.9%; the paper's inverse comparison (no-spec uses 49.1% more) is not the same percentage. MLE-Bench Lite: 22 valid submissions, 19 above median, 17 medals; no claim of best overall score. The paper mentions [anonymous code](https://anonymous.4open.science/r/CLEAR-VSS), not vetted.

The lab already requires structured preregistrations and durable runs. Next step is testing a typed, source-anchored specification with separate **assertion**, **evidence**, **implementation**, **acceptance oracle**, **scope**, and **revision** fields. Compare narrow repair of a dependency graph with full regeneration under changed requirements; measure accepted outcomes, unnecessary invalidation, repair budget, false completion, and human review separately. Prioritize inexpensive local fixtures before funding external agents.

## Combined hypothesis

A practical compound system may use:

1. source-retaining observation handles and compact candidate-generation cards;
2. cheap decision models or exact rules for when to demand more evidence;
3. persistent, versioned task specifications with explicit acceptance oracles;
4. authenticated, non-amplifying authority receipts checked independently at release;
5. durable publication with current audience/freshness views.

These mechanisms compose conceptually; source reports do not establish their joint performance. The next empirical priority is support-set authority under transformations, then a source-only observation card test with actual small models and independently checked output preservation.
