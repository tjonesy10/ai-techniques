# X606: frozen ATE reference comparison

[Protocol](../../docs/causalds-ate-reference-check.md) and evaluator committed at 371e9967dccfbee47610bd154506c1e9e0500dda before acquiring five pinned public reference files. All four X605 hypotheses untouched. No upstream execution, model inference, replacement or new reference access beyond the four selected ground truth files and grader.

| Metric | Result |
|---|---:|
| Exact node and graph sets | 4/4, 4/4 |
| Directed edges | 18/18 |
| Explicit conceptual observed / latent masks | 4/4, 4/4 |
| Complete valid and minimum-cardinality families | 4/4, 4/4 |
| Independently named query / physical map | 0/4, 0/4 |
| Canonical full task answers | 3/4 |
| Unsupported task hold / operational holds | 1/4, 4/4 |
| Altered claims rejected | 15/15 |
| Exact replay / gates | yes, 6/6 |

Adjustment counts in frozen cohort order: 1, 0, 3, 16 under both inferred graphs and canonical named references. The zero-set publisher marks nonidentifiability; X605 safely left the answer blank, and the evaluator cannot retroactively submit the answer. The proxy scene matches the canonical family but variant-sensitive official grader parity is not established. Actual data/measurement correctness remains ungraded. No real-world causal, learned proposal accuracy or deployment claim. All-HOLD baseline supplies no full task answers.

Acquisition 11.245 wall / 0.316 CPU seconds; comparison with independent recount and controls 0.009578 wall / 0.009582 CPU seconds. Setup, human interpretation and complete workflow cost not measured. Three focused regressions passed; exact same-reference replay is not replication. No power measurements.

## Reproduce

    python -m tools.x606_reference /tmp/x606-refs > /tmp/x606-references.json
    cmp /tmp/x606-references.json runs/X606-dev-001/references.json
    python -m tools.x606_compare /tmp/x606-references.json > /tmp/x606-comparison.json
    cmp /tmp/x606-comparison.json runs/X606-dev-001/comparison.json
    python -m unittest tests.test_x606_compare

The reference projection retains exact variable-identity digests, not raw mechanisms. [Projection](references.json), [graded receipt](comparison.json).

Next: stop repeating this exhausted cohort. Transfer the source-admission/independent-outcome pattern to a fresh bounded trace-led symbolic program-learning task, with hard-problem research gate before new design. Compare simple code, directly compiled recurrent execution and optional learned proposals, separating acquisition cost from verified behavior. No change to frozen proposals or operational authority.
