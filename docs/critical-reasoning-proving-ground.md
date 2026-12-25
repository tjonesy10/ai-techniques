# X13: checkable conclusions and countermodels

Critical reasoning begins by separating what is entailed by evidence from what is merely plausible. This is a bounded formal reasoning test, not natural-language truth discovery. Each signed literal ("a" or "~a") is a distinct proposition; explicit negation is not absence. A rule derives its head if every listed premise is already established. Contradictory signed facts do not imply arbitrary conclusions. Ask whether positive and explicit negative query are entailed: supported, refuted, conflict, or unknown.

## Frozen design

Sixteen public templates times eight deterministic renamings, order permutations and irrelevant distractors (128 correlated development queries). Gold status manually fixed per template. Compare:
- Weak graph-reachability baseline: turns any multi-premise rule into alternative one-premise edges.
- Strong exact forward closure baseline: applies all premises, returns status only.
- Certified solver: same forward rules but returns ordered fact/rule ID proof for each entailed sign and a closed set of true signed literals omitting the sign (a countermodel) for each unentailed sign. Rule syntax is positive Horn logic over signed atoms; not unrestricted classical negation.

A separate verifier accepts a proof only if source IDs exist, every rule premise proved earlier, and target derived; rejects malformed or duplicate steps. Countermodel must contain all facts, satisfy every implication, contain only vocabulary, and omit relevant target. Verify both signs and derive status from certificate types; never trust a status assertion alone. An exhaustive signed-atom assignment oracle separately checks the gold status by testing all possible models. It sees no solver output. Same contributor authored templates and all components; not independent authorship. Proof checker does not claim to validate external factual truth.

Negative controls: fabricated source, missing premise, ungrounded cycle/wrong order, irrelevant proof, duplicate proof step, arbitrary status, omitted fact in countermodel, violated rule, countermodel containing target, invented atom, malformed certificate. Positive controls verify a valid known/unknown pair. No paid compute. Predictions: certified and exact closure both 128/128 correct, all certified outputs pass, oracle agrees with fixed gold, weak graph loses on conjunctive traps. All deliberate invalid certificates rejected. Report baseline errors, count checked assignments, certificate steps and control outcomes; no energy or general critical-thinking claim. If a control is accepted or oracle disagrees, stop and preserve failure. Run `python3 benchmarks/reasoning/evaluate.py --out runs/X13-dev-001/report.json`.
