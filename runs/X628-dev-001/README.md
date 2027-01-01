# X628 — fit-only retrospective order-event prediction

[Protocol](../../docs/order-log-baselines.md), implementation and tests frozen at `40a1e05f2c30654351baad17fc7c55bfdc15f777` before source fetch. [Receipt](receipt.json). All six integrity gates passed.

| Arm | Correct / 10,211 | Accuracy | NLL | High-confidence errors / releases (>=0.9) | Median CPU s | Keys |
|---|---:|---:|---:|---:|---:|---:|
| majority | 1,888 | 18.49% | 1.85700 | 0 / 0 | 0.0640 | 1 |
| suffix1 | 7,880 | 77.17% | 0.49959 | 290 / 5,200 | 0.0704 | 8 |
| suffix2 | 8,170 | 80.01% | 0.35768 | 145 / 5,345 | 0.1080 | 19 |
| suffix3 | 8,170 | 80.01% | 0.35842 | 145 / 5,345 | 0.0720 | 32 |
| elapsed | 8,158 | 79.89% | 0.36171 | 145 / 5,304 | 0.0800 | 72 |
| gap | 8,149 | 79.81% | 0.36453 | 145 / 5,194 | 0.0760 | 82 |
| both | 8,149 | 79.81% | 0.36938 | 145 / 5,156 | 0.1000 | 121 |
| state | 8,170 | 80.01% | 0.35952 | 145 / 5,345 | 0.1000 | 53 |

No enriched candidate qualified. Both suffix2 and suffix3 got the same 8,170 labels correct; suffix2 used 19 keys versus 32 and slightly lower NLL. Per preregistration retain suffix3 as designated comparison; include suffix2 as a simpler control on fresh assessment. State had identical hard predictions, slightly worse NLL and larger key count. Elapsed and gap arms traded errors (elapsed +68/−80, gap and both +162/−183) and lost net accuracy. High confidence is not authorization: 145 incorrect of 5,345 suffix3 >=0.9 predictions. No operational release.

Five repeats with exact predictions, rotated order; CPU measurements are short and noisy, include prefix extraction and arm-specific state update, not source ingestion. Fit time and total cost separately in receipt. Entire run 11.885 CPU s, 20.687 wall s, 127,560 KiB peak RSS. Same-source recount, four targeted regressions, no independent real-world truth claim. Assessment sequences not captured for modeling; no raw rows published or BPI reserve used. Retrospective adjacent completion, not live ingestion, termination, intervention or policy.

Next preregister a separate assessment-only prediction freeze using unchanged fit counts, fixed suffix1/2/3 and global baseline; report paired comparison and confidence errors, no retuning or operational use. A separate fit-only uncertainty analysis may be designed without accessing assessment outcomes.
