# X309: source-only primitive call candidate generation — negative adoption

[Protocol](../../docs/bfcl-primitive-candidate-protocol.md). Unlike X306's privileged gold/swap options, neither candidate generator receives answers. Public [BFCL v3](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/tree/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda), declared Apache-2.0. Separate question files from allowed reference answers; no reference rows excluded after fixed schema eligibility. Out of 400 simple and 258 live_simple rows, 100 and 66 respectively meet single-turn/single-function/all-required primitive fields, ≤4 fields, ≤1600 bytes. No function-name overlap between cohorts. Prior X136 did not use these two slices. No raw user text or argument values archived.

| Cohort | Method | Top1 | Top8 | All fields individually top8 | Fields covered | Empty |
|---|---|---:|---:|---:|---:|---:|
| Simple (100) | Global | 5 | 11 | 24 | 147/256 | 20 |
| Simple (100) | Field-aware | 11 | 17 | 26 | 154/256 | 20 |
| Live simple (66) | Global | 9 | 20 | 20 | 56/113 | 2 |
| Live simple (66) | Field-aware | 13 | 20 | 22 | 60/113 | 2 |

The field proximity heuristic raises rank-one accuracy in each cohort but fails to increase top8 candidate coverage on live requests. Both cohorts pass two of four gates (no top1 regression and CPU budget), fail 50% coverage and +10 point gain. Gold candidate absent in 46/66 live cases; the field-level shortlist misses at least one correct value for 44/66, so reranking the supplied candidates cannot solve most cases. Teasing apart candidate recall and ranking shows why the earlier gold-supplied role-binding result is not end-to-end proof. Two live cases have all fields individually represented yet beam misses the complete call.

Measured proposal CPU global/field: simple .06915/.08345s; live .05626/.07780s. Live CPU/top8 correct .00281/.00389s; setup .00692s and scoring .00322/.00290s, not included in proposal-only cost. Cheap but narrow. Prior model experiments were not scored on these prompts; no model inference here. Strict local equivalence over allowed per-field alternatives is not official BFCL scoring, semantic verification, or permission. The restricted eligible subset excludes optional and composite fields; unknown model pretraining overlap, no actual calls or power.

332 candidate sets and scored rows, 2,038 candidate answer checks and 738 field checks audited independently. Byte-identical repeated raw source-only generation and hashed receipts, altered rank rejected. Next improve source-backed value proposal coverage on a separate development source or try actual model-assisted value generation on the frozen test without gold injection; do not tune on live outcomes.

[Report](report.json) · [Generation timing](generation.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
