# X600: independent publisher-reference comparison

[Protocol](../../docs/causalds-binding-reference-check.md) and evaluator committed before reference acquisition at d9f0a0f823eb9c4518077b70a3754ce1d8ee7050. Four already frozen X599 source-only hand-authored hypotheses; no revised labels or proposals, new model inference, reserve scenes, numerical data, or upstream execution. Verified four public generated reference files and pinned grader bytes against immutable tree; retained projected references only.

| Metric | Result |
|---|---:|
| Exact node sets | 4/4 |
| Exact directed graph sets | 4/4 |
| Directed edges matched | 13/13 |
| Explicit latent sets matched | 4/4 |
| Explicit conceptual observed sets matched | 3/4 |
| Explicit independently named query available | 0/4 |
| Complete backdoor families matched | 2/2 |
| Full task answer accepted | 1/4 |
| Unsupported or partial task HOLD | 3/4 |
| Operational releases | 0/4 |
| Injected claim/scope mutations rejected | 14/14 |
| Byte-identical acquisition and grading replay | yes |

Graph and adjustment families match the generated benchmark; they do **not** establish real-world causal truth, learned extraction, or permission to act. The mismatch (scene_000744) is substantive: a variable the publisher includes in its **conceptual** observed set is only accessible in the calibration schema, rather than directly present in the main measurement schema. X599 explicitly kept that category distinct instead of silently treating proxy/main-table presence as conceptual observation. Preserve two explicit fields for conceptual observability versus actual measurement availability, and apply this distinction prospectively on new source groups; no repair against these targets. True role order is not independently scored because the frozen reference projection did not find an explicit named query. ATE no-backdoor result did not assert nonidentification (though the publisher has that label); the other ATE task has one valid set but no priority-method answer; ETT has no supported executable answer. Thus three remain HOLD at full-task level despite graph agreement. Only the sketch supplies the requested directed graph. All four operationally held. All-HOLD baseline gives zero answered tasks and zero operational releases.

Six preregistered gates pass; first acquisition 9.616 s wall / 0.344 CPU s, comparison 0.102 s wall / 0.103 CPU s (Python stdlib). Source interpretation cost unmeasured; no full-workflow economic claim. Three post-measurement regression tests include reversed reference edge, changed conceptual mask, and empty adjustment set inserted into a no-sets reference; every stale comparison rejected. No power or paid compute.

Next: freeze a small, independent explicit two-axis observation contract and task dispatch, then evaluate on new unassigned public source scenes, not these four. The missing capability is source-to-contract acquisition and full estimand/priority dispatch, not backdoor search. A real model test must use independent fresh tasks and exact verification, not train on this cohort.

## Reproduce

    python -m tools.x600_reference /tmp/x600-refs >/tmp/x600-references.json
    cmp /tmp/x600-references.json runs/X600-dev-001/references.json
    python -m tools.x600_compare /tmp/x600-references.json >/tmp/x600-comparison.json
    cmp /tmp/x600-comparison.json runs/X600-dev-001/comparison.json
    python -m unittest discover -s tests -p test_x600_compare.py

[Projected publisher references](references.json), [comparison and audit](comparison.json).
