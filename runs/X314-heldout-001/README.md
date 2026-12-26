# X314: fresh Glaive source evidence and abstention

[Protocol](../../docs/glaive-abstention-source-evidence-protocol.md). 24 source-only cases, 36 distinct tool names disjoint from X312, 48 actual Dory forwards (paired direct/evidence prompt). Repaired reference parser frozen before new output: 8 callable, 14 no-call, 2 unscorable. No gold or baseline candidates supplied to model.

| Policy | Correct call | Wrong call | Held callable | No-call proposed | No-call held | Explicit hold | Invalid | Case CPU s/correct | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 7 | 0 | 1 | 13 | 1 | 0 | 2 | 104.41 | baseline |
| direct_literal | 6 | 0 | 2 | 2 | 12 | 0 | 2 | 121.81 | 6/6 |
| evidence | 8 | 0 | 0 | 11 | 3 | 0 | 3 | 97.82 | 5/6 |
| evidence_literal | 7 | 0 | 1 | 3 | 11 | 0 | 3 | 111.80 | 6/6 |

All registered gates passed for direct_literal, evidence_literal. Gate decisions use the unchanged direct prompt comparator, not a best-of-four comparison. All inference costs including unscorable cases retained; each policy's per-case CPU uses its own prompt arm and, where applicable, measured literal-check cost. Two actual prompt arms, four replay policies, not four separate model runs. Whole process: 1517.32 CPU s, 260.10 wall s, 3,301,300 KiB peak RSS.

The independent parser and alternate literal match checked 48 readouts, 96 policy decisions and 75 values; a copied incorrect flag was rejected. No-call labels describe a synthetic reference assistant's next turn, not independently adjudicated authority. Literal occurrence neither proves the role of a value nor the user's intent; transformations can be correctly inferred without a literal match. Invalid generation and explicit hold are separate. No actual tool calls, power measurements or paid compute.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Process receipt](dory1.receipt.json)
