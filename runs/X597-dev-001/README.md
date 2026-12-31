# X597: frozen Dory causal reasoning, independent grading

**No correct conceptual answers from either Dory arm on this five-task public developmental cohort.** Both arms used the same pinned model and prompt, with different recurrent depth. The research-agent authored typed graph proposals, fixed before inference or evaluator access, matched all five publisher responses and all 24 directed graph edges. This is evidence for separating language interpretation from exact symbolic reasoning, not proof that an automatic graph-extraction model exists or that typed human/agent authoring is cheap.

[Protocol](../../docs/causalds-dory-symbolic-grading.md) committed at 16a93ad8093f84caeb696a25524137edd55b622d; comparison and independent audit implementation frozen at 42f6b38893e0fe57cbe5002741a0be64eadea69b before reference access. Input, typed baseline and predictions at [X596](../X596-dev-001/README.md) are unchanged. Six source receipts verified at upstream b1d8abbc1bc1c54d3e7aaa33a504070e883b7da2: original grader (read only), five exact official public evaluator references. Scope excludes other scene payloads, tables, reserve, new inference and upstream execution. CC0 upstream with separately attributed CauseNet CC BY 4.0 provenance. Only graph and applicable population ATE/valid adjustment-set metadata retained.

| Arm | Exact / 5 | Wrong shaped-valid | Invalid shape | Held | Mean conceptual score | Historical model CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Dory 1 loop | 0 | 2 | 0 | 3 | 0.0 | 1982.414 |
| Dory 2 loops | 0 | 0 | 1 | 4 | 0.0 | 2464.800 |
| Typed source interpretation | 5 | 0 | 0 | 0 | 1.0 | Unmeasured |
| Always HOLD | 0 | 0 | 0 | 5 | 0.0 | Not measured |

- One-loop submitted an empty adjustment-set collection on an explicit nonidentifiable task, and an empty skeleton on a four-edge graph. Neither is correct; **empty list is not the set containing the empty adjustment set**.
- Two-loop produced one unrelated object; it failed the strict requested schema, and the fifth task timed out. Invalid/missing answers receive no credit, even when the reference label is non_id. This matches the publisher's distinction between invalid output and an explicit nonidentifiability determination. No evidence that extra looping improved this task under the fixed budget. CPU per correct is undefined at both depths, not zero.
- Typed baseline matched all five graph node sets and 24/24 directions. Two conceptual non_id decisions, one adjustment for a confounder, one empty adjustment set, one skeleton. Three operational HOLD decisions remain; two conceptual-only decisions are not numerical effect estimates. In particular, a conceptual graph match does not establish proxy measurement adequacy or justify a causal action.
- This scorer checks strict schema first, then the publisher's exact category, count and set/skeleton F1 semantics (minimum cardinality, not general subset minimality). No fuzzy alias needed for these fixed outputs. It does not execute or claim full equivalence to the upstream evaluator for arbitrary answers.

All 20 arm/task rows independently audited, six raw source receipts and five typed graphs checked, nine deliberate corruptions rejected, byte-exact reference/comparison/audit replay, three targeted tests passed. Acquisition 14.021 wall/0.443 CPU s; comparison 0.097 wall/0.097 CPU s; audit including controls 0.566 wall/0.566 CPU s. Model CPU measured previously by X596; not part of current grading time. No power measurement.

[Reference projection](references.json) SHA256 8a54aac72616f4128f1c5030eb29e324e9e7a58a7bef0003064268b79b95553e. [Comparisons](comparison.json) SHA256 458b2be5b19a1d61f84c881e5013381167e8dd0aea79733ee35fdcf1029ab9d9. [Audit](audit.json) SHA256 7b515a670375be0d4903467b1a189ec4514a3e6d0d8ebd7a97ace752e05d5c4e.

Next: make the typed graph-to-answer path executable with explicit variable bindings, exact backdoor d-separation and independently checked enumeration, then qualify on a new source cohort. Treat no valid backdoor as insufficient to declare nonidentifiability without an identification proof; keep explicit HOLD for unsupported cases. Compare the ordinary exact implementation to a compiled recurrent specialist only after semantics are established. The observed text-to-graph bottleneck remains: qualify a separately frozen language-to-graph proposal interface using new source-only inputs and no evaluator labels. Do not retry X596 or tune against these five scored tasks, and do not count a supplied graph as successful extraction by a small model.

## Reproduce

    mkdir -p /tmp/x597
    python -m tools.x597_reference /tmp/x597/raw > /tmp/x597/references.json
    cmp /tmp/x597/references.json runs/X597-dev-001/references.json
    python -m tools.x597_compare /tmp/x597/references.json > /tmp/x597/comparison.json
    cmp /tmp/x597/comparison.json runs/X597-dev-001/comparison.json
    python -m tools.audit_x597 /tmp/x597/references.json /tmp/x597/comparison.json /tmp/x597/raw > /tmp/x597/audit.json
    cmp /tmp/x597/audit.json runs/X597-dev-001/audit.json
    python -m unittest discover -s tests -p test_x597_compare.py

This experiment is evaluator-only; the raw model generation receipts and backend setup costs are in X596.
