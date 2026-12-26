# X266: executable world model, corrected goal references

**All registered gates pass on the remaining 128 VA contexts.** An exact recipe-aware goal compiler recovered 88 correct binary source-label decisions without adding a wrong release. It also used less search work. The engine, heuristic, action inventory and cap were unchanged; only the mapping of a name in a goal to a typed process state changed.

| Fresh (1,024 presentations) | Original X263 | Recipe-aware |
|---|---:|---:|
| Answered | 792 (77.34%) | 880 (85.94%) |
| Correct, binary source label | 788 (76.95%) | 876 (85.55%) |
| Conditional correctness | 99.49% | 99.55% |
| All-eight correct contexts | 98/128 | 109/128 |
| False meta by source label | 4 | 4 |
| Expanded states | 141,413 | 115,096 |
| Process CPU seconds | 36.816 | 33.312 |
| Peak RSS (KiB) | 103,936 | 103,936 |

+88 correct (8.59 percentage points); all 788 previously correct decisions retained; no new wrong releases or false-meta. All 88 presentations from the 11 modified contexts were correct; all remaining 936 presentation and search decisions were unchanged. Search caps fell 29→18; 18.61% fewer expanded states, 9.52% less measured CPU. Candidate and baseline used identical 3,000-state cap.

Development (the earlier X265 set, **not fresh**): 268→332/384, 272→336 answered, 33→41 fully correct contexts; all 64 modified presentations correct, unchanged false-meta count four. Search expansions 64,117→44,543 and CPU 16.714→11.055 seconds. The observed X265 alias defect was repaired, not merely hidden by an abstention.

## Why this worked

In the source “the oven has started baking the potato slices” the identifier potato slices names an **input**, whereas the model's processed output at the oven is baked potato slices. The original compiler emitted the impossible output name. Both simulation engines agreed because they shared that compiler. The repair checks the stated appliance, verb and exact ingredient against the recipe, then emits the unique product. No fuzzy aliasing, behavior learning or changes to model weights. Exact output references already had correct mapping and remain unchanged. This illustrates why source-to-state semantics must be tested independently from transition logic.

## Verification and limitations

Two different physical engines and separately written exact alias matching produced identical baseline and candidate receipts on both splits (176 contexts per arm, 4,224 concrete program timings per arm). All 285 reached witnesses across both arms replayed; 11 fresh changed contexts, 117 unchanged; metadata and every set of eight condition/rotation presentations matched. Fresh candidate receipt repeated byte-identically. Separate audits consumed 42.005 CPU seconds (development) and 99.178 seconds (fresh); peak audit RSS 124,460 and 128,652 KiB. Seven synthetic normalization controls passed. Basic source parser, recipe extraction, search scheduler, action inventory, heuristic remain shared. This is conditional correctness for this text grammar, not general world-model understanding.

One unchanged fresh context `e6aeed5f29aa25dab99b803e1805da3454cc17af776ae747f4be41cbe942c3e2` again had four retained source-label disagreements. Both physical engines replayed a four-step free witness (chef waits three steps while assistant turns left, retrieves lentils, turns right; chef starts preloaded pot while assistant puts lentils on upper counter). Finite presented plans took 6 and 12 steps. Similar X265 development discrepancy uses chickpeas. These remain explicitly wrong against the supplied binary labels in both arms; possible source-label vs model-semantics discrepancy, not an independently adjudicated dataset error. Exact retained letter is not provided by the key.

No model inference, no power, no paid resources. CPU timing is a single paired run plus separate repeat, not statistical evidence of speed across hardware. All short-horizon VA contexts from this source have now been evaluated at some point; the first 24 have not been re-scored under X266. Do not tune against these 200 as new heldout. Next check transfer to the previously scored DA task as a development-only cross-task audit, then a distinct source or a predeclared perturbation test for goal parsing.

## Reproduce

[Protocol](../../docs/tandembench-recipe-goal-protocol.md), freeze `c4504ab9667487da81480bc388f2fbcf11248e7b`. Same pinned inputs and labels as X264. For split `dev` and `fresh`:

```sh
python -m tools.x266_tandem_recipe_goal baseline fresh inputs.jsonl baseline.json
python -m tools.x266_tandem_recipe_goal candidate fresh inputs.jsonl candidate.json
python -m tools.x266_tandem_recipe_goal audit fresh inputs.jsonl answers.jsonl baseline.json candidate.json
python -m tools.x266_tandem_recipe_goal candidate fresh inputs.jsonl repeat.json
cmp candidate.json repeat.json
python -m unittest tests.test_x266_tandem_recipe_goal
```

Fresh candidate SHA-256 `5375c1a8b1f55adffdffe1182a0fe0f2c65f1ab79276ab7bcff162efe500f9cb`. The raw source is not copied into this repository.
