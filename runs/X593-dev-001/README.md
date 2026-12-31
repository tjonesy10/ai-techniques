# X593: Public causal graph and intent reconstruction

Protocol [frozen before acquisition](../../docs/causalds-public-graph-audit.md) at commit `ee0e54d8c960a1b23db9078824ee5c93451277dd`. Six previously selected symbolic CausalDS qualification tasks at pinned source revision `b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2`, attributed to the CausalDS authors and CauseNet as recorded in [X591](../X591-dev-001/README.md). No other scene, aggregate exam, table, grading artifact or model accessed. Task file transports other tasks for that same scene; the acquisition script checks the selected eleven-field identity but only projects prompt, response schema and inputs. No scoring-key values are printed or persisted.

The research agent hand-authored the six graph proposals from public story/schema, without referencing gold edges. The audit is a separate mechanical implementation, not another semantic annotator. Graph edges cite story line numbers. Proxy-only status is based on numbered schema columns matching conceptual names, not demonstrated measurement equivalence. All six proposals have typed graph/intent, with 25 conceptual nodes and 25 directed edges. Seventeen nodes map directly to named columns, five to numbered proxy candidates only, and three are latent. Four sketch outputs have the requested directed/undirected shape. Two counterfactual proposals are held from operational use.

The two held tasks explicitly ask about the **conceptual** observational distribution. Under the stated complete chain, no direct path gives structural zero NDE; in the second graph, adjustment for cumulative alcohol consumption supports ETT under ordinary consistency and positivity. Both conditional conceptual judgments are recorded as true, but neither is a certified estimate or proof of identification from the actual proxy-based schema. A later evaluator-only comparison must score the conceptual judgment separately from operational abstention. This distinction is a key architectural boundary for a world-model worker.

## Checks

- All six frozen tasks and 18 prior receipts matched; all observation columns have a single binding.
- All six graphs passed endpoint, unique-edge, acyclicity and line-range checks; output shape and explicit holds matched the typed intent. These checks cannot verify whether an edge is semantically entailed.
- Nine deliberately invalid variants were rejected: missing row, corrupted task digest, missing receipts, invalid source line, unknown edge endpoint, directed cycle, unsupported identification release, lost observation map, wrong skeleton response shape.
- Byte-identical proposal and audit replay from the same projected local inputs. No autonomous model generation, scoring, training, or speed/energy claim.

Reproduce from repository root with stdlib Python:

```sh
python tools/x593_public_graph.py /tmp/x593
python tools/x593_proposals.py /tmp/x593
python tools/audit_x593.py /tmp/x593
```

[Proposals](proposals.json) (SHA256 `999ffc00d633209c34d882dd8c42dc6954f58aa2f44088d078dad120efc7e1d4`) are the fixed development predictions for the next experiment. Do not edit them after evaluator access. Next preregister exact grader-only scope and compare all six, distinguishing conceptual graph/identification accuracy from actual observation-distribution adequacy. On a separate freshly frozen source set, compare Dory's graph proposal against simple typed parsing and independent verification; no training on this qualification set or hidden labels.
