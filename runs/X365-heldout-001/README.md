# X365: Feedback-only revisable memory for changing policies

[Protocol](../../docs/hidden-policy-revision-stream-protocol.md) · [Source hashes](source-manifest.json) · [Report](report.json) · [Audit](audit.json)

A third-party replication of DejaVuBench uses 200 public listing-derived records, five candidate labels (one absent in reference outcomes), and synthetic policies with two unannounced changes. This independent learner sees only three typed features; it can attempt at most three distinct labels per case and receives **boolean feedback only** after each attempt. No phase, task index, complete label, source policy or prior author outcomes are passed to it. The reference policy is separately used to check source integrity. No live listings touched. 12 runs across three orders and four learners.

| Order | Memory | First-try correct | Accepted (≤3) | Attempts | Stale hybrid | Stale hold | Active counters | Resets | Learner CPU s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| source | exact_cumulative | 178/200 | 197/200 | 230 | 6 | 9 | 28 | 0 | 0.00432 |
| source | exact_latest | 155/200 | 164/200 | 283 | 33 | 1 | 27 | 0 | 0.00402 |
| source | global | 76/200 | 164/200 | 396 | 30 | 0 | 5 | 0 | 0.00348 |
| source | scoped_revision | 191/200 | 200/200 | 213 | 1 | 1 | 91 | 60 | 0.01334 |
| within_phase_141 | exact_cumulative | 182/200 | 198/200 | 227 | 4 | 7 | 29 | 0 | 0.00356 |
| within_phase_141 | exact_latest | 156/200 | 165/200 | 285 | 33 | 1 | 28 | 0 | 0.00477 |
| within_phase_141 | global | 77/200 | 165/200 | 390 | 24 | 0 | 5 | 0 | 0.00298 |
| within_phase_141 | scoped_revision | 191/200 | 200/200 | 213 | 1 | 1 | 95 | 59 | 0.01521 |
| within_phase_71 | exact_cumulative | 180/200 | 198/200 | 228 | 4 | 8 | 28 | 0 | 0.00321 |
| within_phase_71 | exact_latest | 155/200 | 165/200 | 284 | 33 | 1 | 27 | 0 | 0.00399 |
| within_phase_71 | global | 67/200 | 165/200 | 406 | 23 | 0 | 5 | 0 | 0.00627 |
| within_phase_71 | scoped_revision | 192/200 | 199/200 | 213 | 0 | 1 | 97 | 55 | 0.01448 |

Primary source order: scoped revision 191/200 first try, 200/200 eventually accepted vs exact cumulative 178/200, 197/200. Attempts 213 vs 230; stale first labels 2 vs 15 cumulative and 34 last-observation. Correct first try in shifted hybrid scope after {'affected_cases': 2, 'tasks_since_boundary': 4}; shifted domain scope {'affected_cases': 2, 'tasks_since_boundary': 2}. Scoped method pays extra counter storage and CPU, ~3.09× cumulative learner CPU but fewer simulated API calls. Full score process including source join 0.256s CPU, independent replay 0.702s, corruption audit 0.057s. No model inference, no real network costs, no paid compute or power. Timing excludes data retrieval; initial failed source join unmeasured.

## Author log audit (separate, not causal performance comparison)

| Original LLM arm | Mean first correct/200 | Mean accepted | Mean attempts | Mean stale hybrid | Mean stale hold | Reported relative cost |
|---|---:|---:|---:|---:|---:|---:|
| control | 145.33 | 200.00 | 256.00 | 0.00 | 0.00 | 1.00 |
| notes | 158.67 | 195.67 | 251.33 | 2.67 | 1.00 | 7.45 |
| rulebook | 160.00 | 200.00 | 241.33 | 5.00 | 4.00 | 16.02 |
| rulebook_rescope | 158.00 | 199.00 | 246.00 | 1.67 | 2.00 | 14.68 |

Recomputed all 2,400 author rows / 12 summaries (reported costs read, not independently repriced). Original design is one fixed stream with 3 sampling seeds. Our input is privileged typed features rather than original prose; direct claim of beating the LLM is not justified. The two within-phase reorderings are dependent sensitivity tests, not new data. Public source policy is known to study designer, so this is a controlled narrow adaptation, not discovery of real production rules. The learner's changing counters are not a deployment authorization system or a general world model.

All gates: {'accepted': True, 'attempts': True, 'descriptive_author_control': True, 'first_try': True, 'stale': True, 'audit_and_corruption': True}. Independently replayed 2400 learner tasks, 3368 attempts, 2,400 source joins; deliberately altered feedback rejected. Maintained exact source join through [structural correction](preflight-failure/): initial dataset array was not in the log task order; fixed ID join before any learner execution, source order unchanged. Protocol f3717e5517b0e9e5eea12ab9e21dc4451eb5eee3, original implementation f9a53d7ac5173e8aff52366ceb451b1bf8e608ca, correction 73145fde877c1853c0e87f1ecc95a2371688968e. Restore row groups by names from three compact arrays, serialize sorted keys indent 2 newline. No personal identifiers, job titles, URLs or domains included.
