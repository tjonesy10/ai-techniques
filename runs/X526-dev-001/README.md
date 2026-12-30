# X526: ambiguity-aware clarification over external schema candidates

[Protocol](../../docs/schema-clarification-protocol.md) frozen at `132ee98e04e908aa543bb374c82ce314dde7d370` before scoring. This is a retrospective reuse of X525's 24 pinned external schema groups; it is not a disjoint evaluation or a model generation test. Source and reproduction: clone [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite/tree/e050c44b63a01999cc42380509f89b8c7f7e96cf) at that revision, install jsonschema==4.26.0, run `python3 -m tools.x526_schema_clarification <source-path> runs/X526-dev-001/result.json`. Checks source hashes via X525. No upstream code executed or source data redistributed.

All six gates pass across both traversal orders ([raw results](result.json)). Each stream audits 82 published labels, 38,156 independent candidate verdicts, 476 oracle responses, 2,160 exact survivor snapshots and 2,610 surviving-signature checks. 432 episodes (24 groups × 2 pools × 3 seed evidence conditions × 3 selectors). The outcome counts and digest reproduce exactly. After the first run the consistency audit was strengthened to reconstruct every snapshot, not just final survivors; no selection, labels, outcomes or thresholds changed. All counts shown here are from the strengthened replay.

| Seed | Complete pool: passive / first split / balanced unique correct | Questions asked (same order) | Omitted pool: passive / first split / balanced unique wrong |
|---|---:|---:|---:|
| None | 8 / 24 / 24 | 69 / 41 / 36 | 6 / 19 / 19 |
| First positive | 9 / 24 / 24 | 66 / 35 / 31 | 8 / 19 / 19 |
| All official | 22 / 24 / 24 | 8 / 3 / 3 | 1 / 2 / 2 |

The balanced selector saves nine oracle questions relative to first split over the 72 complete-family episodes (70 vs 79), but uses substantially more selection CPU. With no examples, both active selectors find one correct signature for every complete-family group, versus 8/24 passive. When the correct signature is deliberately omitted, even all independently authored examples plus adaptive queries leave two incorrect unique survivors per active policy; when seeded with none, 19/24. Across all conditions, 95 wrong terminal singletons have independent difference witnesses; the experiment-only full-domain comparison accepts 183 correct and no incorrect singleton. The latter uses a known reference and is not available in unconstrained deployment.

Key architecture consequence: reducing uncertainty over proposals is not the same as reducing uncertainty over **whether any proposal is true**. Active asking is useful for in-family choice but increases false certainty when the candidate family is incomplete. First split is the default inexpensive in-family selector here; retain the balanced selector as an option when the cost of each external response dwarfs its extra CPU. Neither is an authorization gate. Require explicit scope/condition evidence or an independently adjudicated contract before publication; expand the family or hold when that evidence is unavailable.

No model inference, training, real human consultation, or power measurement. Candidate generation is oracle-shaped and likely incomplete for real usage. Full-domain equivalence is only for X525's finite inputs. Next: use a disjoint external corpus with independent language specifications and candidate programs, score candidate-family coverage separately from ranking and clarification, then evaluate an actual small-model interpreter if available.

Measured in the two traversal orders: total preparation CPU 487/436 ms, passive query CPU 2.54/1.50 ms, first split 5.21/4.36 ms, balanced 35.29/30.17 ms (all 144 episodes per policy, including seed filtering, query and simulated response). Full wall 914/847 ms includes all independent audits. These small per-episode costs omit real response effort; no human-time claim.

## Verification

Three focused unit regressions passed; full suite with isolated pinned requirements: 577 tests, 576 passed, one skipped. Corpus (4,511 records), 61 dataset resources, preregistrations, findings/frontier/site, internal links and diff checks all passed.
