# X317: Paired missing/clarified user parameter transfer

[Frozen protocol](../../docs/bfcl-paired-clarification-protocol.md). 144 actual one-token Dory forwards over 12 source pairs (200 paired dialogues, 93 structurally eligible), each with three variants, two contexts and reversed answer order. Source labels are diagnostic READY/ASK/READY, not verified execution authority.

| Context | Decode | Individual exact | Complete both orders | Missing both orders | Clarified both orders | Full triples | False READY either | False READY both | CPU sec/correct triple |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| active | greedy | 7/72 | 0/12 | 0/12 | 0/12 | 0/12 | 1/12 | 0/12 | n/a |
| active | restricted | 22/72 | 3/12 | 0/12 | 3/12 | 0/12 | 5/12 | 4/12 | n/a |
| history | greedy | 2/72 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 | n/a |
| history | restricted | 26/72 | 4/12 | 1/12 | 4/12 | 0/12 | 6/12 | 4/12 | n/a |

0/5 registered gates passed. Do not adopt historical request context alone as a sufficient clarification gate. Restricted and greedy come from identical logits. Case CPU sums include all cases; full process 1948.87 CPU s, 334.48 wall s, 3,279,936 KiB peak RSS. Earlier user messages are requests, not observations or proof of completion; this distinction is explicit in both prompts. The source dataset's paired modification supplies a diagnostic expected label, not perfect semantic truth. No tool calls, no paid compute, no power.

Audit: 144 rows, 12 source pairs and 288 policy decisions; separate pair alignment and reduction checks, copied altered restricted decision was rejected.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Process](dory1.receipt.json)
