# X594: Frozen CausalDS graph comparison

[Protocol](../../docs/causalds-frozen-reference-comparison.md), registered on main at 287c50447d0f1041e5acc48a5ad650743ffdcf6c before acquiring reference fields. X593 proposals remained byte-identical (999ffc00…).

## Results

All six named node sets and all 25 directed edges match the benchmark's conceptual DAG, including latent variables; all six skeletons match. Four actual sketch proposals have F1=1 and exact equality. Both *conditional conceptual* identification judgments match the official NDE/ETT Boolean (true), but both responses were operational HOLD because the exposure is only measured through proxies. **No official answer submission for those two**; do not count HOLD as a correct benchmark response. There were zero missing or extra edges. This is an agent-authored public development reconstruction, not a trained-model or blind benchmark.

## Reference scope and verification

Pinned [grader](https://github.com/andleb/CausalDS/blob/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2/causalds/grader.py), lines 1110–1200 (full conceptual graph, named directed or undirected F1), 1784–1908 (kind-specific identifiability Boolean), 3373 (scene-specific ground truth). [Identification implementation](https://github.com/andleb/CausalDS/blob/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2/causalds/counterfactual_identification.py) distinguishes ETT and natural effect queries. No upstream code executed. Selected six ground_truth.json files contain other fields for each scene; entire files were transported and decoded locally, but only full conceptual node/edge lists and the two selected counterfactual-identification entries were projected. No reserve, tables, other scenes or aggregate results fetched. Public repository evaluator-only paths are not access-controlled private data. The published reference projection records each blob SHA1, byte count and SHA256; exact names required (no alias guessing). The conceptual labels do not establish real-world causal truth or proxy estimability.

Acquisition: `python tools/x594_reference.py` (network; the six scene IDs and immutable upstream revision are fixed). Offline: `python tools/x594_compare.py | cmp - runs/X594-dev-001/comparison.json`; `python tools/audit_x594.py | cmp - runs/X594-dev-001/audit.json`. Both replay byte-identically. Independent matrix/count verification matches all six; nine receipt/reference/score mutations rejected. The checker is independent of the comparison implementation, not an independent external causal authority. Reference snapshot SHA256 e81099039abfd0cd34c2728154fd0dee81be9e30c35b513585567ff219c34502.

## Next

Use a fresh preregistered subset of source-isolated public symbolic tasks and freeze current available model/backend, exact node/task extraction baseline and output schema before inference. Do not include the six exposed references in a model evaluation; keep reserve evaluator labels unopened until predictions freeze. Separate exact graph extraction, conceptual identification and operational observation sufficiency, and compare quality/resources to simple typed baseline. If no actual model is available, qualify the source boundary without claiming model performance.
