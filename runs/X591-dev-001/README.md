# X591: CausalDS source boundary passes; eight cross-bundle scene identities held

Protocol [X591](../../docs/causalds-source-boundary.md), frozen before story/schema acquisition in commit b9a4698781c27f0cf4fc40c1ce56a89cb5646714. Source [CausalDS pinned release](https://github.com/andleb/CausalDS/tree/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2/data); [paper](https://arxiv.org/abs/2607.08093v2). Leban, Saarinen and Sun, *CausalDS: Benchmarking Causal Reasoning in Data-Science Agents*. Scene names and concept pairs draw on Heindorf et al., [CauseNet](https://causenet.org/), CIKM 2020, DOI 10.1145/3340531.3412763.

## Evidence

- Immutable pinned tree metadata, not a clone of the full upstream repository. Preflight verified Git blob identity for [data README](https://github.com/andleb/CausalDS/blob/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2/data/README.md) SHA256 971b72cff51ce72cd32a464611450cb3b7d4cb13cb0b5a58a72a829422505ac7 and [data LICENSE](https://github.com/andleb/CausalDS/blob/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2/data/LICENSE) a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499. The data release declares CC0 1.0, separately identifies CauseNet CC BY 4.0 provenance, and requests evaluation only; no training or tuning.
- 510 public story, schema, and table paths across the main and ablation bundles. Before fetching any scene payload, normalize the CauseNet bundle prefix on scene IDs, compare exact story/table Git blob identities, then hash-rank the remaining main components. Seven main IDs also occur in the CauseNet ablation; one additional main scene shares an exact story/table blob with an ablation. Hold all eight rather than assume renamed verbalizations are independent. Exact hashes and IDs do not settle semantic similarity, graph isomorphism, or renamed observation-layer IDs. There are 100 main singleton components, of which 8 held, 12 qualification, 20 untouched reserve and 60 unassigned.
- Acquired only 12 public stories and their 12 public schemas, totaling 86,953 bytes. All byte lengths, pinned Git blob identities and SHA256 receipt replay match. Schema fields are structured in all 12; five clean, five proxy, two proxy-hard variants. No exam.json, tasks.json, observational table, test feature, reference graph or grading file fetched. Source descriptions remain on the pinned upstream release; only paths/hashes and schema shapes are retained.
- Independent graph traversal and byte audit match the acquisition projection on all 100 groups and 24 payload receipts. Three targeted tests pass; seven manifest mutations and three malformed/forbidden payload controls rejected. Byte-identical replay from the captured local source. Initial strict filename parser rejected observation-layer IDs; corrected to recognize their actual documented prefix before acquisition, without changing the split rule or threshold.
- All frozen source-boundary gates pass. This is limited metadata/bytes/schema validation, not empirical causality, model performance, an independent semantic label audit, blind evaluation, or proof that the same graph does not appear across cohorts. No model or training run.

## Reproduction

Fetch the immutable tree metadata from `https://api.github.com/repos/andleb/CausalDS/git/trees/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2?recursive=1` to TREE.json. The acquisition script uses only its exact immutable 24-path allowlist.

```
python tools/x591_causalds.py TREE.json PAYLOAD_DIR > manifest.json
python tools/audit_x591.py manifest.json PAYLOAD_DIR TREE.json
python -m unittest discover -s tests -p test_x591_causalds.py -v
```

[Manifest](manifest.json) SHA256 78ea7bde4881acb044cbef34085b0b8dce680435083d9c346f6361a9cc2502c7; [audit](audit.json) c7ce136dd1c1812c94f92a0db593ade59c07185823d4c76d42a4007b108487ca. The 24 source payload files are not stored in this repository.

## Next

Move from admission to a bounded, frozen query-identity and executable ground-truth audit on the qualification cohort: inspect the publisher's task/answer separation and generator structure without executing it; project only the selected exam prompts and task contracts; isolate evaluator-only artifacts. Select exact graph-based identification tasks, independently reconstruct possible worlds/interventions with ordinary code, test abstention and contradictory controls. Only then score model proposals at matched resource budget. Keep reserves untouched. A CausalDS pass would verify a synthetic stated-world mechanism; real-world source identity remains unresolved in X590. Avoid retracing the same source metadata unless its revision changes.
