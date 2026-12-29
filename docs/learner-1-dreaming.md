# Learner-1: a specialized memory maintainer

Reviewed December 29 UTC from [Supermemory's December 22 release](https://supermemory.ai/learner-1/) (Prasanna AP and Dhravya Shah; model behavior, training, production and appendix). No local weights, size, training compute or reproducible training dataset identified in the release. No service called or data submitted.

## Mechanism and evidence

Learner-1 separates offline consolidation from task execution. A dedicated learned model receives observations plus prior memories and emits new entries, replacements preserving history, extensions, deductions and timed expiry. Compact textual reasoning stages precede writes. The developers train on sequential synthetic/real worlds across 47 categories using SFT then modified GRPO, with an LLM evaluator checking source support, entity/status alignment, omissions and redundant additions. Deliberately corrupted writes test the evaluator.

The private 262-question/10-person/14-month test uses the same Sonnet 5.6 reader; reported system costs include writing memory:

| Memory system | Accuracy | USD/task | Approx. USD/correct (derived) |
|---|---:|---:|---:|
| Learner-1, 10 retrieved | 88.5% | .014 | .0158 |
| Learner-1, 20 retrieved | 92.4% | .018 | .0195 |
| Learner-1, 50 retrieved | 94.3% | .028 | .0297 |
| Opus 5.6 notes | 96.6% | .065 | .0673 |
| GPT-6.3 Astra notes | 98.5% | .099 | .1005 |

Production write mix shifted: updates 6→24%, inferences 3→31%, expiry 0.3→18%. More of these writes is not itself evidence of higher quality.

Public benchmark results are **whole-system**, not isolated Learner-1 scores: LongMemEval-S 94%, LoCoMo 93%, DolphinBench 83%, ATM-Bench .768, BEAM-10M .705 (corrected scoring). The company's [research results](https://supermemory.ai/research/) acknowledge question-guided prompt/retrieval tuning, differing readers/judges and BEAM scoring changes. Compare only paired reruns with the same reader, retrieval budget and grading rules.

## Relevance and proposed test

This is external-memory continual adaptation, not evidence of online weight updates or a recurrent transformer. Our own [memory authority gate](persistent-worker-formal-memory-gate.md) addresses a failure mode a learned curator alone cannot: information entering later context is not permission to act. Our [hidden-state experiment](../runs/X459-dev-001/README.md) shows that compact, perfectly consistent inferred behavior can be wrong outside its hypothesis family.

A complementary design is a **dreamer-to-program pipeline**:

1. Keep authorized, immutable observations with event time, actor, source revision and provenance. Preserve exact history subject to retention/deletion policy.
2. Have a specialized small model propose typed deltas; distinguish facts, uncertain inferred rules, workflow guidance and pending/completed outcomes. Exact operations are idempotent, scope-bound and revision-checked. Expiry affects retrieval; deletion needs separate policy-compliant removal of original evidence, derived views and indexes.
3. Accept semantic deductions only with independent evidence or trusted review. Keep candidate rules and their competing hypotheses available; schedule discriminating observations rather than silently generalizing from a successful interaction.
4. Compile a confirmed bounded rule into a typed recurrent specialist only where the compiler contract applies. Keep direct code as baseline, guard publication, and invalidate dependent artifacts on relevant source corrections.
5. Evaluate improvements by completed future tasks, not how many memories are created. Compare append-only retrieval, exact incremental state, generic model curation, compact specialized proposal model and gated curation plus verified skill reuse. Same reader and fresh world families; include stale rules, corrections, conflicting evidence, changed people/status, adversarial source directives and expiry. Account for full ingestion, dreaming, queries, review, training and repair; independently score historical/current recall, accepted work, false promotions and missed learning. A bad inferred rule must stay inert even when compact and useful-looking.

This is a candidate for stage C/E of [weight-space and looped research](weight-space-looped-focus.md), after family adequacy and identification. It does not establish that extra matrix execution is beneficial, and does not replace the immediate counterexample study.
