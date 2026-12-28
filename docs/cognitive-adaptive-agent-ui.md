# Cognitive-adaptive agent interfaces

Reviewed 2026-12-27: Minko Gechev, [Cognitive-Adaptive UIs](https://blog.mgechev.com/2026/12/23/cognitive-adaptive-ui-system1-system2/) (Dec 23, 2026); [prototype code](https://github.com/mgechev/cognitive-adaptive-ui). Author describes a browser-classifier/route-prediction prototype with three demo applications and no real-world controlled user study. Treat inferred interaction modes as uncertain display preferences, not a diagnosis or validated measure of cognition.

The useful pattern is a lightweight local controller that estimates whether a user wants exploration, an intermediate view, or detailed comparison. The prototype uses an activity-conditioned three-state HMM; absent signals provide neutral evidence, frustration is separate from deliberation, content identity remains stable across display modes, and layout changes are deferred to navigation. The author reports sub-millisecond client classification and estimates generation latency at 200–400 ms; neither is a locally replicated end-to-end result. Background prediction and caching avoid blocking rendering but consume compute and may waste speculative calls. System 1/2 is a conceptual design inspiration, not a proven classification label.

## Application to our lab

A human–agent workbench could present the same verified state at different levels of detail, rather than generate a different account of reality:

- Overview: verified milestone, unresolved questions, next independent action, explicit blockers, and source links.
- Review: current vs proposed state; evidence, competing hypotheses, source revisions, acceptance gates, failures, costs, and action approval boundaries.
- Stuck: simplify the explanation, expose an explicit action or clarification, and retain the original context and decisions.

Start with a fixed, accessible layout plus an explicit view toggle. Add a small on-device controller only if it beats this baseline. Inputs should be volunteered text-first signals (requested detail, selected view, opted-in interaction events); no camera, face inference, cross-user profiling, or covert telemetry. Maintain a manual override, hysteresis, no layout changes mid-read, and deterministic fallback. Never hide warnings, approvals, failures, or material uncertainty in the brief view. No LLM call is necessary to render typed records. If generation is valuable, cache only approved display transformations, not inferred personal state. Authorization and truth remain invariant across views. See [trajectory provenance](agent-trajectory-provenance-review.md).

## Candidate test

First use synthetic/replayed task intent sequences, including missing signals, ambiguous interactions, rapid shifts, accessibility/keyboard-only operation and false confidence. Compare fixed overview, explicit toggle, and HMM controller with bounded transitions. Independent checks: all mandatory evidence and risk fields remain visible/accessible, override always wins, no mid-task reflow, no hidden or extra actions, matched task-completion criteria, switch frequency and latency, unnecessary speculative generation, and CPU/bytes. Synthetic intent labels test mechanics only. Any claim about user benefit requires separate consent-based real sessions and measures such as time to correct decision, error rate and review effort, rather than engagement or conversion. Human mode prediction has not been validated.

## Related unresolved practitioner lead (2026-12-28)

[Kamil Bachanek's December 27 post](https://x.com/k_bachanek/status/2137198832261775371) describes a retrospective on his 2026 design process in the publicly accessible X oEmbed text. Its linked [X article](https://x.com/i/article/2137129302961410048) returned HTTP 403; a public third-party index lists an apparently matching article titled *Anatomy of Agentic Design Process*, but the primary article itself could not be read. Do not attribute workflow details, tools or results to the author until the original article or user-provided text is available. This is a design-workflow lead, not an evaluated architecture or training technique.
