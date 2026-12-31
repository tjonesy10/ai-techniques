# X592 public exam contract qualification

[Protocol](../../docs/causalds-task-contracts.md) was committed before acquisition (2d61d0df2e73e6e934f2a6b239832726b0c92a7e). [X591](../X591-dev-001/README.md) pinned the twelve-scene scope. CausalDS data CC0; underlying CauseNet CC BY 4.0, cite Leban, Saarinen and Sun (2026), Heindorf et al. (2020, DOI 10.1145/3340531.3412763). Evaluation only.

## Result

All 12 selected scenes have one exam item, each matched exactly to its public tasks.json variant across the 11 frozen contract fields. Four causal sketches and two counterfactual-identification items are symbolic graph-audit candidates. The other six items require numerical data (three predictions, one mediation, one collider phenomenon, one effect estimate); not graph-audit candidates. All selected items are retained. No grading artifact, table or reference label acquired. One shared exam file necessarily contained other scenes' prompts in transport and local decoding; only qualification rows were projected, with no prompt text persisted in the repository. The temporary exam file was deleted after the audit and replay. Do not claim the twenty reserve prompts were never transported or a blind benchmark.

All 13 immutable file receipts (2,168,247 bytes), exact variant and key joins, metadata-based candidates, independent indexed recount and repeat gate passed. Seven deliberately corrupted receipts/manifests rejected. Three targeted unit tests passed. Source agreement is not proof of correct prompt semantics, recoverable graph or answerability. A later independent audit must reconstruct graph/identification intent from the public story and schema, bind task contract (including interventions, targets, observation proxies), freeze findings, then compare against explicitly scoped evaluator-only grade data. Never expose reference fields to a model. No model or runtime performance claim.

## Reproduce

Pinned tree: https://api.github.com/repos/andleb/CausalDS/git/trees/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2?recursive=1

```sh
python -m tools.x592_contracts /tmp/cds-tree.json runs/X591-dev-001/manifest.json /tmp/x592-public runs/X592-dev-001/manifest.json
python -m tools.audit_x592 /tmp/cds-tree.json runs/X591-dev-001/manifest.json runs/X592-dev-001/manifest.json /tmp/x592-public runs/X592-dev-001/audit.json
python -m tools.x592_contracts /tmp/cds-tree.json runs/X591-dev-001/manifest.json /tmp/x592-public /tmp/x592-repeat.json
cmp /tmp/x592-repeat.json runs/X592-dev-001/manifest.json
python -m unittest discover -s tests -p test_x592_contracts.py
rm /tmp/x592-public/exam.json
```

[Digest-only manifest](manifest.json) and [audit](audit.json). No upstream code was executed, nor new dependencies installed.
