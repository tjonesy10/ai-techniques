# X323: Two actual small models rank fixed read-tool candidates

[Frozen protocol](../../docs/bfcl-read-candidate-model-ranking-protocol.md). 72 actual one-token forwards, 36 each on Dory one loop and Inkling three loops. 18 X322 development cases, both orders, identical top-four source-only candidates. Cue baseline 9/18 exact, coverage ceiling 13/18. No gold in prompts. Greedy and restricted use the same logits; agreement and selective policies are replays, not additional model calls.

| Policy | Exact | Wrong | Held | Escalated cases | Case CPU sec | CPU sec/exact |
|---|---:|---:|---:|---:|---:|---:|
| cue | 9/18 | 9/18 | 0/18 | 0 | 0.016 | 0.002 |
| dory1_greedy_agreement | 1/18 | 0/18 | 17/18 | 18 | 554.430 | 554.430 |
| dory1_greedy_forward | 6/18 | 6/18 | 6/18 | 18 | 291.203 | 48.534 |
| dory1_restricted_agreement | 2/18 | 1/18 | 15/18 | 18 | 554.430 | 277.215 |
| dory1_restricted_forward | 10/18 | 8/18 | 0/18 | 18 | 291.203 | 29.120 |
| dory1_selective | 5/18 | 3/18 | 10/18 | 11 | 319.923 | 63.985 |
| inkling3_greedy_agreement | 0/18 | 0/18 | 18/18 | 18 | 2395.966 | n/a |
| inkling3_greedy_forward | 0/18 | 0/18 | 18/18 | 18 | 1217.322 | n/a |
| inkling3_restricted_agreement | 1/18 | 0/18 | 17/18 | 18 | 2395.966 | 2395.966 |
| inkling3_restricted_forward | 11/18 | 7/18 | 0/18 | 18 | 1217.322 | 110.666 |
| inkling3_selective | 5/18 | 2/18 | 11/18 | 11 | 1430.935 | 286.187 |
| both_agreement | 1/18 | 0/18 | 17/18 | 18 | 2950.380 | 2950.380 |
| dory_then_inkling | 2/18 | 1/18 | 15/18 | 18 | 2544.203 | 1272.102 |

Selective Dory 2/4 adoption gates, selective Inkling 2/4. Neither selective policy passed every adoption gate. The pure cue baseline is dramatically cheaper; any model gain must justify additional compute. Case CPU includes measured candidate-generation/ranking CPU amortized from X322 and selected actual inference cases only; these are counterfactual route costs. Actual processes: Dory 557.37 CPU s/98.39 wall s/3,283,044 KiB peak RSS; Inkling 2399.26 CPU s/416.01 wall s/7,739,556 KiB. Both actual model processes ran sequentially. No energy measurement, real tool effects, or automatic action authority.

Audit: 72 raw model readouts and 144 same-logit choice identities, candidate membership check, recomputed report, copied altered decision rejected. Shared source split and scorer. These were previously ranked development cases; transfer on fresh tasks/models remains required.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Dory process](dory1.receipt.json) · [Inkling process](inkling3.receipt.json)
