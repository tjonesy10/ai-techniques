# Resource-efficiency audit: compare success, not just operations

Q13/Q14 retrospective audit through X50. Run from the repository root:

```sh
python3 tools/resource_comparisons.py --out /tmp/resource-audit.json
python3 -m unittest discover -s tests -p test_resource_comparisons.py
```

This generates 38 scoped comparisons of 14 pinned historical runs and a field inventory of 33 run records from X18 onward. The selected comparisons are descriptive, not preregistered experiments or a complete meta-analysis. The inventory lists candidate numeric field paths, not validated or equivalent units. Each row records its quality numerator, matched attempted count, a single resource axis, total and per-accepted cost, and measurement boundary. No rankings across workloads. Zero accepted outcomes yield undefined per-accepted cost and no count-dominance claim. Equal or improved accepted counts with lower axis cost do not establish full system cost superiority, especially when subgroup performance differs.

## Tradeoffs visible now

| Run | Finding | What it means |
|---|---|---|
| X08 | Keyed checkpoints: 25% fewer effect calls, 12/12 recovered in both arms | Cooperating local destination only |
| X19 | Exact incremental learning: 81.8% fewer training rows, 87.5% less fit/update time; compressed state 5.9% larger | Computation not storage win; checkpoint overhead excluded |
| X20 | Exact reversals: 79.9% fewer vectorized rows, candidate compressed state 3.15x active raw | Provenance has a cost; different retention boundaries |
| X24 | Fractional bound expands 11.5% fewer nodes but runs 3.73x slower | A more sophisticated bound can be worse |
| X39 | A* expands 63.6% fewer nodes but takes 20.4x as long as BFS on 32 matched tasks | Fewer operations do not imply lower elapsed time |
| X40 | Bounded repair takes 8.1% of fresh exact elapsed, but misses 11 exact optima | No equal-quality saving; certify or fall back |
| X43 | ARLoop gets 10/12 vs 6/12; 17% more elapsed, about 30% less elapsed per correct | Emphasize success-normalized cost, still tiny synthetic task |
| X44–X46 | Projection and source IDs can reduce bytes, with extra messages for some protocols | Contract and transport shape matter; source completeness not correctness |
| X47 | Same two correct choices in full union and repeated evidence; dedup saves 38.1% tokens, 42.6% elapsed | Efficiency without acceptable quality is insufficient; none beats 6/24 first-option baseline |

| X48 | Parallel 4 masks: 22/48 exact tokens vs confidence-one 21/48, 75% fewer forwards, 75.5% lower forward+scoring elapsed; one exact sentence each | More rounds not better on this diagnostic |
| X49 | MDLM-first exact fallback: 1.26% fewer checks but 20.9× elapsed; 12 feasible and four unsat in both | Neural budget unnecessary on typed constraints |
| X50 | Qwen full 11/48 vs body 10; MDLM full/body 8/48 each; full heuristic 20/48. Each model adds tokens for question, no robust answer advantage | Exact execution not semantic verification; separate tokenizers and no baseline elapsed measured |

## Next measurement contract

Record actual success, failures/abstentions, workload and stage boundaries, calls, model input/output tokens, wall elapsed (cold readiness separately), storage and memory where meaningful, retry/review counts and time, network messages/bytes, published or actual unit price with date and provider, and whether each field is measured, estimated, unavailable, or not applicable. Capture failures as resource-consuming attempts; never silently drop them. Compare identical independent quality contracts on matched workload and hardware. Only calculate USD/success with an explicit cost boundary and known prices; otherwise null. Track human review separately until a defensible valuation exists. Do not equate no incremental paid calls with zero total cost. No wall-power or energy measurement until the maintainer reopens that track.

A practical next improvement is a resource-gated router with a visible abstention and review budget, not a universal cost score. Register the quality floor and budget before running; report where the simpler baseline wins.
