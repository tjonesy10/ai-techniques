# X302: matched Inkling routing and model agreement — adoption gates failed

Actual pinned Inkling 2 Mini IQ1_S, 64 new CPU forwards with identical X301 prompt manifest. Weight verification/download 288.92s and runtime setup 68.20s, not included in inference. [Protocol](../../docs/inkling-wsp-route-protocol.md).

| Inkling context | Full | Current only |
|---|---:|---:|
| Both-order exact cases /16 | 3 | 9 |
| Wrong agreed | 0 | 1 |
| Both-order explicit HOLD /4 | 0 | 0 |
| False dispatch presentations /8 | 6 | 6 |
| Scoring CPU s | 1143.27 | 1013.12 |
| Tokens | 4088 | 3440 |

Process 374.98 wall s, 2160.20 CPU s, 7,901,760 KiB peak RSS. Current context improves 6 cases without losses but only 3/6 context gates pass. Current-only model agreement as a proposal gate:

| Policy | Correct supported /12 | Wrong /16 | Held /16 | Model CPU s/correct |
|---|---:|---:|---:|---:|
| Lexical alone | 12 | 2 | 2 | not measured |
| Dory both-order agree | 9 | 1 | 6 | 27.05 |
| Inkling both-order agree | 9 | 0 | 7 | 112.57 |
| Both models/four readouts agree | 6 | 0 | 10 | 209.43 |
| Lexical and Dory agree | 9 | 1 | 6 | 27.05 |
| Lexical and Inkling agree | 9 | 0 | 7 | 112.57 |

The cross-model gate passes zero wrong and half supported but fails lexical coverage and cost gates. Inkling-only agreement is cheaper and retains more correct proposals in this small development set; consensus is not a semantic authorization or general safety proof. The separate HOLD count above measures explicit correct HOLD, whereas policy holding includes disagreement, invalid or withheld proposals. No actual tool actions or model training. Independent audit reconstructed 128 readouts, 64 model pairs, 192 policy decisions and rejected a copied corrupted label. The next external experiment uses previously frozen API-Bank cases, not the same authored fixture.

[Report](report.json) · [Audit](audit.json) · [Inkling readouts](inkling3.tsv) · [Rows](rows.jsonl)
