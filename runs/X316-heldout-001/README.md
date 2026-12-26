# X316: BFCL one-tool relevance/irrelevance transfer

[Protocol](../../docs/bfcl-abstention-transfer-protocol.md). 24 source-only BFCL live single-tool cases, 24 distinct tool names disjoint from X310, 48 actual Dory forwards (paired direct/evidence prompt). Source relevance split and exact answer scorer frozen before new output: 12 callable, 12 no-call, 0 unscorable. No gold or baseline candidates supplied to model.

| Policy | Correct call | Wrong call | Held callable | No-call proposed | No-call held | Explicit hold | Invalid | Case CPU s/correct | Gates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 11 | 1 | 0 | 10 | 2 | 0 | 2 | 64.23 | baseline |
| direct_literal | 7 | 0 | 5 | 4 | 8 | 0 | 2 | 100.93 | 4/6 |
| evidence | 11 | 1 | 0 | 11 | 1 | 0 | 1 | 69.78 | 5/6 |
| evidence_literal | 7 | 0 | 5 | 5 | 7 | 0 | 1 | 109.66 | 4/6 |

No alternative passed every registered gate. Do not promote the evidence prompt or literal filter as an abstention solution. Gate decisions use the unchanged direct prompt comparator, not a best-of-four comparison. All inference costs including unscorable cases retained; each policy's per-case CPU uses its own prompt arm and, where applicable, measured literal-check cost. Two actual prompt arms, four replay policies, not four separate model runs. Whole process: 1478.08 CPU s, 252.23 wall s, 3,302,292 KiB peak RSS.

The alternate model parser, exact argument check and alternate literal match checked 48 readouts, 96 policy decisions and 82 values; a copied incorrect flag was rejected. No-call labels are BFCL irrelevant-tool benchmark labels, not permission decisions. Literal occurrence neither proves the role of a value nor the user's intent; transformations can be correctly inferred without a literal match. Invalid generation and explicit hold are separate. No actual tool calls, power measurements or paid compute.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Process receipt](dory1.receipt.json)
