# X599: source-only conceptual bindings

[Preregistered protocol](../../docs/causalds-explicit-binding-cohort.md), committed before source acquisition at ab3306fcea1e531fee5480e25033e95079cbd2a5. Eight fresh unassigned singleton scenes; no X595, qualification, reserve or quarantine members. Verified all 25 public source blobs (Git object and SHA-256) at the pinned revision and identical 11-field task contracts for eight public exam/catalog pairs. Four matched the frozen symbolic graph scope; four excluded (three parquet, one symbolic bias diagnostic).

From the four admitted descriptions, authored typed hypotheses with exact variable names, story line addresses, directed edges, estimand and role bindings. This is manual source interpretation, not automated extraction. Two eligible ATE backdoor checks matched the independent X598 active-path oracle. One has no valid adjustment set; the other has one, but the treatment's conceptual availability is explicitly stipulated by the task and does not establish availability as an exact measured main-table column. One ETT task held because its estimand is unsupported; one causal sketch retained as a skeleton hypothesis without an invented query. All four are operational HOLD. The latter two did not invoke the solver.

| Integrity measure | Result |
|---|---:|
| Exact public source receipts | 25/25 |
| Matching public task contracts | 8/8 |
| Admitted hypotheses with line evidence | 4/4 |
| Observed-vs-proxy substitutions accepted | 0/2 |
| Exact executable receipt checks | 2/2 |
| Injected identity/authority/shape/address/query mutations denied | 29/29 |
| Replay | byte-identical manifest and bindings |

All six integrity gates passed; no causal accuracy gate. No scoring labels, private paths, data tables or model calls. An in-scope but wrong edge can pass structural checks; line address/name validation is not semantic verification. The proposed graph and observations remain hypotheses, not source-certified ground truth. Some explanatory antecedents occur in earlier source paragraphs, so the source node and edge line references jointly bind the candidate; this does not establish the relation. No numeric effects, clinical conclusions, or operational actions. Timing of the cached acquisition replay was ~0.16 wall seconds and binding ~0.13 wall seconds before final controls; not a comparative benchmark.

Next: separately preregister a reference-only evaluation on these frozen proposals, including directed edges, observation assumptions, exact backdoor sets and unsupported query coverage; distinguish publisher agreement from causal truth. Do not change proposals after opening references. Treat the underlying publicly transported examination as developmental, not uncontaminated.

## Reproducibility

Fetch the immutable tree metadata from https://api.github.com/repos/andleb/CausalDS/git/trees/b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2?recursive=1 into a local tree JSON, and then:

    python -m tools.x599_inputs tree.json /tmp/x599-inputs /tmp/x599-manifest.json
    cmp /tmp/x599-manifest.json runs/X599-dev-001/manifest.json
    python -m tools.x599_bindings /tmp/x599-manifest.json /tmp/x599-inputs /tmp/x599-bindings.json
    cmp /tmp/x599-bindings.json runs/X599-dev-001/bindings.json
    python -m unittest discover -s tests -p test_x599_bindings.py

No story or reference payload is committed. See [manifest](manifest.json), [frozen bindings](bindings.json).
