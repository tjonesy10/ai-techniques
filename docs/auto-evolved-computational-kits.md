# Auto-evolved kits for verified computational skills

Primary source: [Kohli et al., arXiv:2612.13014v1](https://arxiv.org/abs/2612.13014v1), December 8, 2026. Reviewed abstract, Sections 2, 3.2 and discussion on December 29 UTC, focusing strictly on transferable computational methodology. No biological implementation, external code execution, spending or independent replication.

## What is different

The authors evolve reusable executable modules before deploying an agent, optimizing them separately using reflective search (GEPA/HELIX). Modules can combine conventional algorithms and fitted components; deployment agents inspect and compose them. Directly evaluable tasks use a fixed objective; tasks without an exact evaluator use a predictive proxy instead. That distinction is fundamental: proxy performance never establishes actual success.

Reported development expenditure is $20–80 in model tokens per kit; an estimated end-to-end harness search would cost 10–20 times as much. Table 1's constrained computational puzzle suite: direct model 90→92/100, tool-assisted baseline 99→99, kit alone 100→100, kit-assisted agent 99→100 (first attempt to two retries). Four benchmark puzzles were used in development, so the result is not a wholly unseen test. Per-puzzle cap 90 minutes, 16 logical CPUs; agent caps 200 turns/$5. Independent validation and full hardware costs remain open.

## Opportunity: a library which learns to do more with less

Use this approach for benign algorithmic and software research, not nucleic-acid design. Unlike a growing prompt library, an evolved kit is executable and separately testable. It generalizes the research lab's idea of a dreamer that learns procedures from traces: feedback improves the program library, while the serving model stays frozen. It fits the existing [Learner-1 review](learner-1-dreaming.md) and [weight-space focus](weight-space-looped-focus.md).

The first kit should target **finite-state system identification and counterexample discovery**, where we already have independent reference oracles. X459's restricted-family false certificate is a useful failure to learn from. Do not optimize on X459 evaluation cases and then count those same cases as independent evidence.

Proposed interfaces (not implemented):

- `propose(evidence, hypotheses, remaining_budget) -> typed candidates`: query selectors or bounded rule programs. No arbitrary tool access or unreviewed host code.
- `evaluate(candidate, oracle, budget) -> trace, exact outcome, accounted cost`: reference checks stay outside editable artifacts.
- `qualify(candidate, independent_family, contract) -> immutable receipt or hold`: disjoint behaviors, seeds and sizes, out-of-family counterexamples, termination and mutation checks.
- `select(qualified_kit, context, budget) -> plan`: bounded deterministic router first, small language model only if necessary and measured.
- `compile(qualified_rule, target) -> versioned artifact`: ordinary executable code and optional recurrent tensors; tie each to source hash, assumptions, revision and numerical acceptance. Invalidate when evidence changes.

## Comparison design

Begin after the immediate family-adequacy study; not a substitute for it. Freeze a development set and untouched challenge families before any evolution. Compare exact exhaustive/reference search, active identification, random mutation portfolio, reflection-guided typed program search, independently selected portfolio, and agent-orchestrated portfolio. Run the portfolio without a model as a separate baseline. Reuse a reviewed compiler rather than implementing a second general compiler.

Measure accepted correct observable traces, counterexamples found, false-certification and hold rates, oracle symbol/query counts, CPU time/RAM, model calls, construction costs, retrieval/selection overhead and future executions needed to amortize development. A simpler no-agent/no-neural kit wins when cheaper for the same quality. Require a separate model-family boundary and independent verifier; never let the optimization loop rewrite the acceptance contract or validate itself. Only finite supported claims should be marked verified.

If this proves useful, extend to theorem-backed scheduling/constraint solvers, exact data reconciliation, verified query planning and proof-guided mathematical search. For mathematical conjectures, an improved candidate search is not a proof; require a separately checkable certificate or proof. No biological datasets or tools needed for this workstream.
