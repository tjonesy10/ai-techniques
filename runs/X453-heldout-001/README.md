# X453: schema-addressed numeric count and sum transfer

Frozen [protocol](../../docs/persistent-worker-schema-transfer.md), [registration](preregistration.json), [freeze](freeze), [start](start), [end](end).

**Three of six gates pass; no adoption based on the full transfer target.** Fresh table-disjoint selection found 82 independently eligible SQUALL/WTQ questions: 77 numeric equality COUNT, 5 SUM, below the preregistered minimum of ten SUM. Of 214 grammar matches, 82 excluded by previous/used table, 11 shape, 2 literal type, 3 unsupported literal/target, 34 source disagreement; 82 eligible. The typed catalog supports 70/82 (85.4%, below 90%); top1 31/82 (37.8%), top5 48/82 (58.5%, below 80%). COUNT 67/77 supported, 47/77 top5; SUM 3/5, 1/5 top5. Simulated annotation-derived correction recovered 22 additional cases beyond top5. All 140 actual local SQL outputs matched the source target, including equal-valued revision; all 70 old receipts held, none requests and signature alterations held, and signed approval/report replay matched. Three deliberately corrupted diagnostic records rejected and repeated trace exactly.

Measured local run 2.485 s wall, 2.483 CPU s, 234,556 KiB peak process RSS; repeat 2.415 wall, 2.413 CPU s, cumulative high-water 238,660 KiB. Source downloads and digest verification before timing; measured source parse, ranking, SQLite and independent verification. No neural inference or human authorization. Source annotation is used only for cohort agreement and simulated authority. This is not a representative general SQL benchmark.

## Error analysis before another eval

[Retrospective diagnostic](error-analysis.json): all 12 structural failures are **mixed numeric/other filter cells** (e.g. integer rankings alongside a total row, fractional points alongside integers, missing-value punctuation). Whole-column type inference prevents valid integer equality on those tables. Preserve raw text and source lineage alongside an explicit, independently derived nullable numeric column view; do not silently strip units or pretend a text value equals a number. Fix the representation using a focused regression, then measure language ranking on a new source-disjoint cohort. The 22 supported but unlisted plans rank 6–10 (11), 11–50 (8), >50 (3): merely widening the shortlist does not solve intent. No new evaluator was necessary to identify either root cause. Find another separately sourced SUM cohort rather than relax the minimum after seeing results.

## Reproduce

Fetch the pinned sources from X451's [run](../X451-heldout-001/README.md). From repo root:

```sh
python3 -m tools.x453_squall_schema /tmp/x451/squall.json /tmp/x451/wtq.zip /tmp/x453-replay
python3 -m tools.audit_x453_failures /tmp/x451/squall.json /tmp/x451/wtq.zip runs/X453-heldout-001/receipts.json
```

[Metrics](metrics.json), [receipts](receipts.json). Trace hash: 5b979dac48dfd015b303d3e8798934018346cb59756ffd0648577e272e1bef1e.

All 451 existing regression tests ran: 450 passed, one skipped; the two focused X453 regression tests also passed. Corpus/preregistration/resource/link validation passed.

Post-run repair: [mixed source column views](../../docs/mixed-source-column-views.md) and [focused regression](mixed-view-regression.json) address all twelve known representation failures. The original scores and preregistered gates remain unchanged.
