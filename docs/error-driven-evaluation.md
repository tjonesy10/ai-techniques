# Error-driven evaluation and independent evidence

The maintainer's guidance on 2026-12-28 is to start with observed traces, fix straightforward bugs directly, and invest in expensive evaluators only where a behavior needs repeated iteration. This is a research planning rule, not permission to omit safety or correctness checks.

## Triage before expanding an evaluation suite

1. Inspect a representative set of actual errors, with valid counterpart cases. Attribute failures to the first broken contract (ingress, representation, retrieval, interpretation, computation, authority, persistence, or grader). Separate cause from symptom and preserve ambiguous cases.
2. Count the affected workload and assess consequence. Rank by frequency, impact, preventability, expected recurrence, and full lifecycle cost of a proposed evaluation. A rare high-consequence violation can outrank a common cosmetic error.
3. Fix deterministic implementation defects with narrowly scoped regression tests. Use existing tests, invariants, schema contracts, and independent exact computation before creating a new model-judged benchmark. Do not build a new evaluator solely to rediscover a known bug.
4. For repeated uncertain behaviors (semantic interpretation, retrieval relevance, calibration, reasoning, coordination), invest in a reusable evaluator with representative positives and negatives, source-grounded acceptance, and a frozen disjoint cohort before scoring. Measure grader disagreement, cost, maintenance burden and actionable signal; sample expensive human/model review where appropriate. Do not use the diagnostic examples as a new holdout.
5. Retain hard guards for authority, revision, external effects and data integrity even when no failures have yet appeared. Formal tests and reference checks are cheaper than an incident. Stop redundant eval development where a simple enforced invariant already resolves the failure.
6. Review the development and regression portfolio regularly: track what decision each check changes, execution/labeling cost, failures caught, false alarms, and duplication. Retire or consolidate only with preserved detection and documented evidence, not merely because a test is expensive.

## Independent evaluator discovery

Avijit Ghosh and Irene Solaiman's [Mapping the AI Evaluation Ecosystem](https://huggingface.co/blog/mapping-evaluation-ecosystem) (Dec 17, 2026) describes a [directory of 72 third-party evaluators](https://huggingface.co/spaces/hfpolicy/ai-evaluator-rolodex). Their inventory finds 31 with documented pre-release or embedded access, 25 of those headquartered in the US or UK, and just 20 organizations offering both public benchmarks and tools. The directory is a discovery resource, not a quality ranking or a comprehensive survey. It highlights expertise, disclosure, unequal model access and cost as practical evaluation constraints. No external evaluator was engaged.

For the lab, record who produced each result, which model/access and version they had, whether the code/data/rubric are public, what independent reproduction is possible, and any selection or funding conflict. Separate producer-reported, internally independently checked, reproduced by independent contributors, and externally assessed evidence. Prefer domain-appropriate independent acceptance over generic judge agreement. For private or sensitive evaluations, publish only permitted methodology and aggregate results; absence of public items is not proof of no evaluation. Reuse existing open tools/datasets when they match the actual failure, not because they have a popular leaderboard.

## Applied to X451: fix the representation, then measure interpretation

The [X451 report](../runs/X451-heldout-001/README.md) showed 77/496 supported original count queries and 419 held because the fixed two-category projection did not represent them. The [retrospective source audit](../runs/X451-heldout-001/diagnostics/error-analysis.json) checks every recorded case against the SHA-pinned original SQUALL annotation and WTQ table, including exact source table hashes and original count. It uses the existing X451 normalization and lexical features, without learning a new ranking rule. All 496 are already observed development cases.

| First broken contract | Cases | Structurally expressible with X452 |
|---|---:|---:|
| Referenced source column not binary | 418 | 418 |
| Binary column exists but projection selected another | 1 | 1 |
| Correct projection, wrong first option (explicit simulated correction) | 6 | 6 |
| Correct first option | 71 | 71 |

Of the 419 inaccessible cases, 418 (99.8%) are a deterministic representational restriction, not a failure to reason about the number. The remaining one is a projection choice. X452's generic text/equality/count representation can express the annotated plan for all 496 old cases under its declared size limits. This is an oracle-assisted capacity audit, **not** 496 new executions, a general SQL result, or an estimate of language understanding.

Even among the 418 structurally excluded cases, 349 contain a literal mention of the target value after normalization; 357 have a unique highest lexical value/header score, 43 tie for highest and 18 rank below another candidate. Across all 496, 417 have a unique highest score, 59 tie and 20 rank below another candidate. The six corrected cases have zero literal target mentions. The unresolved language problem is therefore different from the structural defect. No new expensive model evaluator would have fixed the binary restriction.

**Next:** carry X452's existing source/authority regression checks forward; freeze a truly disjoint external numeric-equality/SUM cohort. Measure candidate coverage, shortlist hit rate, and independently verified execution separately. Examine new failure traces to choose whether an expensive model or human evaluation is warranted. Do not tune on X451 and claim a held-out gain. Review actual generic-boundary crash behavior separately as a deterministic correctness risk.

Reproduce diagnostics (local published sources, see X451 for pinned download URLs and licenses):

```sh
python3 -m tools.audit_x451_failures /tmp/x451/squall.json /tmp/x451/wtq.zip \
  runs/X451-heldout-001/receipts.json /tmp/x451/error-analysis.json
cmp /tmp/x451/error-analysis.json runs/X451-heldout-001/diagnostics/error-analysis.json
```

No model calls, new scored cohort, additional runtime release, or power measurement.

## Trace-based evaluation infrastructure

[Future AGI and TrajectDB review](future-agi-trajectdb-review.md): consider an optional offline trajectory store and typed failure-replay adapter. Preserve pending/skipped/failed evaluations rather than silently passing missing scores. Independently verify source and scope, reconstruct environment state or hold, and retain hard deterministic gates outside learned or composite judges. Assess actual ingestion, restore and review effort before adding infrastructure.

## Software change verification

The [agent verification loop](agent-verification-loop.md) translates Warp's verification and factory lessons into a scoped local diagnostic, premerge acceptance packet, independent behavior verification and formal-model correspondence. A local profiler records what was actually run without altering CI, shrinking tests or giving merge permission.
