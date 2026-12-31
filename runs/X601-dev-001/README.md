# X601: dual-axis observation and bounded dispatch

[Protocol](../../docs/causalds-two-axis-dispatch.md) and dispatcher frozen at bc5001ae56fbf259d1a5143112e4100d17902e36 before fetching this source cohort. Eight fresh singleton unassigned public scenes excluding all prior X595 and X599 members; 25 blob receipts and eight exact 11-field task contracts. No grading references, data tables, model inference or upstream execution.

Three admitted symbolic graph tasks, five outside the scope. Separate conceptual observation hypothesis and computed schema measurement tier on all 14 named nodes; eight appear by exact name in the main schema, six only in calibration. Numbered proxy columns never grant direct availability. Conceptual status is source interpretation here (no explicit mask for this cohort), not an independently verified result. All remain operational HOLD.

| Metric | Result |
|---|---:|
| Public blob/contract identity | 25/25, 8/8 |
| Admitted graph hypotheses | 3/3 |
| Named nodes / directed candidate edges | 14 / 15 |
| Main measurement / calibration-only | 8 / 6 |
| Sketch task candidates | 1/3 |
| Unsupported counterfactual (ETT, NDE) HOLD | 2/3 |
| Actual admitted ATE identification cases | 0 |
| Invalid mutations rejected | 20/20 |
| Replay | byte identical |

The implementation can emit bounded ATE method labels (no causal path takes priority, then backdoor), valid-set counts and minimum-cardinality sets if the task supplies exact conceptual observation scope; checks graph receipts with the independent X598 path oracle, plus independently implemented directed reachability. Never infer nonidentifiability from lack of backdoor. Five targeted tests include no-path priority, backdoor count and sets, latent confounder abstention, unsupported counterfactual HOLD, and explicit mask conflicts. These are synthetic controls, not new externally graded ATE evidence. The frozen eight-scene sample happened to give no ATE task, so the empirical gate for executable ATE receipts is unexercised and **not** counted as passed. Five integrity gates passed; the executable-source gate remains incomplete, despite the synthetic controls passing. The hypothesis is not established by the three graph proposals. No inference cost or energy result.

Next: first evaluate these already frozen graphs against publisher references (without repairing); then use task-type metadata alone to preregister a fresh ATE-enriched cohort drawn exclusively from remaining unassigned groups. Validate both conceptual and measured availability separately, method priority and full answers. Do not choose cases based on reference labels or on successful outputs. No labels opened here; source semantic interpretation remains untested.

## Reproduce

Acquire pinned tree metadata at https://api.github.com/repos/andleb/CausalDS/git/trees/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2?recursive=1 into tree.json.

    python -m tools.x601_inputs tree.json /tmp/x601-inputs /tmp/x601-manifest.json
    cmp /tmp/x601-manifest.json runs/X601-dev-001/manifest.json
    python -m tools.x601_bindings /tmp/x601-manifest.json /tmp/x601-inputs /tmp/x601-bindings.json
    cmp /tmp/x601-bindings.json runs/X601-dev-001/bindings.json
    python -m unittest discover -s tests -p test_x601_dispatch.py

[Source receipt manifest](manifest.json), [frozen hypotheses and answer candidates](bindings.json).
