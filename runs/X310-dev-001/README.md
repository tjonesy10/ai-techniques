# X310: real source-only Dory call value generation

[Protocol](../../docs/bfcl-model-value-proposal-protocol.md). Dory2.0-4B Q4 one-loop, six CPU threads, source-only full JSON generation, 96-token cap. Pinned BFCL v3 simple/live_simple, 12 hash-chosen rows apiece from prior X309 source eligibility. This is a **development replay** on already examined cohorts, not an independent held-out result. No gold or source answer values fed to the model; no source-derived candidates inserted into the prompt. The baseline is X309 field-aware beam with eight candidates. The mixed beam prepends the typed model object if valid and retains at most eight unique calls. All live primary gates pass; use fresh domain transfer before promotion.

| Cohort | Valid model JSON | Model exact | Baseline top1/top8 | Mixed top1/top8 | New/lost top8 | Mixed CPU/correct |
|---|---:|---:|---:|---:|---:|---:|
| simple | 12/12 | 11 | 0/1 | 11/11 | 10/0 | 30.166 |
| live_simple | 11/12 | 9 | 2/4 | 9/9 | 5/0 | 36.019 |

Actual model process total 658.358 CPU seconds, 114.171 wall seconds, 3,301,324 KiB peak RSS. CPU per correct is per-case model plus baseline generation CPU, excluding process overhead and verification; do not interpret it as full lifecycle cost. Simple case model CPU 331.820s, live 324.157s; separate model process accounts for load/overhead. The model generates proposals, not proof of source grounding or permission.

## Gates

- simple: 5/5, cpu_budget=pass, fifty_percent=pass, no_loss=pass, no_top1_loss=pass, two_more=pass
- live_simple: 5/5, cpu_budget=pass, fifty_percent=pass, no_loss=pass, no_top1_loss=pass, two_more=pass

Independent alternate object parser, source manifest and beam reconstruction, 296 exact call checks and 699 field checks verified across 24 rows; altered copied flag rejected. No raw prompts, raw model output or values stored, only hashes and outcomes. Primitive required fields only; unknown model pretraining overlap. Strict local allowed-value equivalence, not official BFCL or actual task success. All 24 inference rows attempted. No actual calls, paid compute or power measurement.

The important comparison is the coverage of source-only model proposals versus a cheap literal generator. Next test a distinct source family and matched Inkling without gold injection; retain schema validation separately from evidence/authorization. No tuning against this cohort as holdout.

[Report](dory1-report.json) · [Audit](dory1-audit.json) · [Hashed receipts](dory1-rows.jsonl) · [Model process](dory1.receipt.json)
