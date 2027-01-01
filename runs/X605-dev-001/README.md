# X605 source-only graph bindings

The [protocol](../../docs/causalds-ate-source-bindings.md) was frozen before reading the four X604 projections (commit 0e40c14). Reacquired source-only files and compared the exact manifest against X604; no evaluator/reference access, data tables, model inference or replacement. All four original source hypotheses passed structural binding and paired exact graph verification. Three conceptual answers were emitted, one no-valid-backdoor hold; all four operationally held. The physical availability axis remains distinct from explicit conceptual masks. This is an interpretation proposal, not a real-world causal claim or independently graded accuracy result.

28 deliberate mutations rejected, two scoped regression tests passed, paired replay byte-identical. The graph counts in order are 1, 0, 3, 16; they establish agreement between algorithms conditional on authored graphs only. No unsupported output was guessed. Next freeze reference-only grading, compare graph/mask/query identity and answer agreement separately, with no retries or tuning. No deployment, inference or efficiency claim.

Reproduce:
```sh
mkdir -p /tmp/x604-source
python -m tools.x604_inputs /tmp/x604-source > /tmp/x604-replay.json
cmp /tmp/x604-replay.json runs/X604-dev-001/manifest.json
python -m tools.x605_bindings runs/X604-dev-001/manifest.json /tmp/x604-source /tmp/x605-replay.json
cmp /tmp/x605-replay.json runs/X605-dev-001/bindings.json
python -m unittest tests.test_x605_bindings
```
Dispatch run 0.00459 CPU and wall seconds (excludes reacquisition, manual interpretation, replay, tests and publishing; these costs not measured). Six preregistered mechanical gates passed. No power measurement.
