# X282: BFCL tool-selection schema clues (negative)

Frozen main: `e89ca5343d0366e17075a93a30cdb51e90ae50f4`.
Protocol: [registered evaluation](../../docs/small-model-bfcl-schema.md).
Source pins and license context: [X136 assets](../X136-heldout-001/assets.json).
295 of 1,053 relevant and 59 of 882 irrelevant cases were eligible after
structure and length filters; hash-ranked 8 each. 128 actual forwards
across Dory1 and Inkling3; 64 per backend. Independent audit passed five
tamper controls and reconstructed selection, prompts and both-order labels.

Restricted choices, 32 presentations each:

| Policy | Both-order exact /16 | Relevant /8 | Irrelevant /8 | Wrong tool presentations | False tool on irrelevant | Agreed wrong tools |
|--|--:|--:|--:|--:|--:|--:|
| Lexical | 7 | 5 | 2 | 18 | 12 | 9 |
| Dory description | 3 | 3 | 0 | 18 | 14 | 1 |
| Dory + schema | 0 | 0 | 0 | 18 | 13 | 0 |
| Inkling description | 0 | 0 | 0 | 18 | 13 | 0 |
| Inkling + schema | 0 | 0 | 0 | 19 | 13 | 0 |

Raw invalids: Dory 1 vs 16, Inkling 28 vs 32. Schema gains/regressions:
Dory 0/3, Inkling 0/0. Both registered adoption gates failed.
Both-order agreement on schema was zero for both, so no agreed incorrect
tools does not mean successful or safe routing. Lexical matching is also
unsafe as authority. No tool argument validation, actual tool calls, or
execution. Restricting a first token to a letter is not a semantic check
and is not the official BFCL generation protocol or a general tool-use test.

| Model | Description CPU s / tokens | Schema CPU s / tokens | Whole CPU s | Wall s | Peak RSS KiB |
|--|--:|--:|--:|--:|--:|
| Dory1 | 295.451 / 4,250 | 389.881 / 5,822 | 689.053 | 119.554 | 3,272,300 |
| Inkling3 | 1,226.385 / 4,376 | 1,584.857 / 6,406 | 2,815.151 | 492.052 | 7,795,780 |

Setup CPU 0.180 s; lexical ranking CPU 0.002872 s. No energy/power.
Model checkpoint/runtime and benchmark-source pins in prior registered
protocols. Small selected sample, altered prompts include truncated tool
descriptions; schema clues also increase tokens. No claim of contamination
absence. Next test missing-premise classification on human-verified paired
source problems (X283). Inputs not republished: reconstruct with
`tools.x282_bfcl_schema.prepare(source,out)`; then copy archived manifest
and TSV/process receipts and run independent auditor.
