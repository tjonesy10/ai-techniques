# X602: independent dual-axis comparison

[Protocol](../../docs/causalds-dual-axis-reference-check.md) and evaluator frozen at ba56989307e5c9fd61c98c2b104de4afb2db045a before reference access. Three untouched hand-authored X601 source hypotheses. Acquired only three pinned public reference JSON files and one pinned grader; verified Git blobs and SHA256, no upstream execution. Retained exact identity digests, not raw reference mechanisms.

| Outcome | Result |
|---|---:|
| Exact node and directed graph sets | 3/3 |
| Directed edge matches | 15/15 |
| Explicit conceptual observed / latent masks | 3/3 each |
| Main / calibration-only source names | 8 / 6 |
| Independent reference measurement map scored | 0/3 |
| Explicit independently named queries | 0/3 |
| Full task answer correct | 1/3 |
| Unsupported task HOLD | 2/3 |
| Operational releases | 0/3 |
| Injected claim/scope mutations rejected | 15/15 |
| Exact replay | yes |

All six preregistered gates pass. The previously ambiguous distinction between conceptual observation and actual measurement is now represented without disagreement on these three fresh developmental scenes. This does not establish measurement correctness beyond the X601 source-schema checks, generalization, or real-world causal truth. The sketch is the only full response; unsupported ETT and NDE remain HOLD even though the benchmark marks both identifiable. All-HOLD baseline answers no tasks. No ATE contract is present, so the empirical method-priority/adjustment-count dispatch gate still needs a separate cohort. No model call, no performance claim for learned proposal generation, no paid compute or power measurement.

First acquisition 10.292 s wall / 0.306 CPU s; comparison including independent verifier and controls 0.0055 s wall / CPU s. Replay uses cached immutable bytes. Interpretation cost not measured, no full-workflow efficiency claim. Three post-measurement regression tests include changed edge, changed conceptual mask, and stale reference path within the projected data.

Next: use remaining unassigned singleton scenes from X591 and choose an ATE-enriched fresh cohort using only public task metadata before any interpretation or reference access. Freeze selection and dispatch, then independently grade the actual supported method/count/minimal-set outputs. Do not reuse or revise these scored cases.

## Reproduce

    python -m tools.x602_reference /tmp/x602-refs >/tmp/x602-references.json
    cmp /tmp/x602-references.json runs/X602-dev-001/references.json
    python -m tools.x602_compare /tmp/x602-references.json >/tmp/x602-comparison.json
    cmp /tmp/x602-comparison.json runs/X602-dev-001/comparison.json
    python -m unittest discover -s tests -p test_x602_compare.py

[Reference identity projection](references.json), [comparison and audit](comparison.json).
