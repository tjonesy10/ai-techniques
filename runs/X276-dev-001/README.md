# X276: bitemporal state projection and verified tool rendering

[Frozen protocol](../../docs/small-model-temporal-memory.md), main commit `86405238ab89ca05dada06dd107f0f6c4672bb52` before inference. Eight new synthetic typed temporal questions, 48 real CPU model forwards. Dory one-loop Q4_K_M and Inkling fixed three-loop IQ1_S, one-token raw/restricted label on same logits. Exact Python selects records using effective and receipt cutoffs; independent SQLite confirms the outcome. No external dataset, learned tool call, training, paid computation or power.

| Model/policy | Exact /8 restricted | Invalid raw | Rejected wrong restricted proposals | Prompt tokens | Adjusted CPU s / correct |
|---|---:|---:|---:|---:|---:|
| Dory history | 2 | 0 | 6 | 1,540 | 60.16 |
| Dory projection | 1 | 0 | 7 | 521 | 45.60 |
| Dory tool result | 1 | 0 | 7 | 528 | 46.81 |
| Inkling history | 3 | 0 | 5 | 1,488 | 137.87 |
| Inkling projection | 0 | 5 | 8 | 496 | undefined |
| Inkling tool result | 5 | 0 | 3 | 502 | 35.97 |
| Direct typed exact tool | 8 | N/A | 0 | 0 | ~0.0000037 |

History versus projection cuts prompt tokens by 66% (Dory 66.17%; Inkling 66.67%) but **does not improve accepted answers**. For Inkling, feeding the computed answer rather than state gains three previously wrong and loses one previously correct, reducing adjusted CPU/correct from 137.87 to 35.97 seconds (73.9%). All four preregistered gates pass only for this renderer against Inkling's history baseline. The other three comparisons fail. Even when given the exact answer, Dory misrenders seven and Inkling three. This is a raw one-token interface and tiny synthetic diagnostic, not proof either model cannot use tools with a suitable production interface. Since the typed tool already knows the result, passing it through an LLM is unnecessary and less safe here. Use exact result release and reserve the model for interpreting ambiguous requests. The verifier prevents releasing wrong choices but abstains rather than recovering a correct choice; no claim of perfect model memory.

Whole model process receipts: Dory 215.08 CPU s, 38.81 wall, 3,264,712 KiB peak RSS; Inkling 773.15 CPU s, 134.31 wall, 7,829,904 KiB peak RSS. Exact Python projection+evaluation summed about 29.7 microseconds across eight tasks before model execution; small timings noisy, not end-to-end production latency. Model per-case times include context creation, prompt and greedy selection; tool CPU charged to relevant arms, compilation/source preparation/audit excluded. All 48 raw/restricted results recorded, no missing, no retry.

Independent SQLite selects state with both cutoff constraints and highest effective day then receipt number; all eight gold answers and 24 distinct prompts reconstructed from frozen fixture (48 model-prompt pairs), five temporal controls pass; independently rejects every wrong restricted proposal. No independent model replication.

Next: test language-to-typed-query proposal and clarification separately from exact state execution, and compare source-linked verification and format at matched external tasks; do not tune these eight development cases as holdout.
