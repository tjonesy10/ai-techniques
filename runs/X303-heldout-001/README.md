# X303: actual Inkling external API-Bank scope diagnostic — negative

Frozen [protocol](../../docs/api-bank-scope-protocol.md) and [source fixture](../../benchmarks/api-bank-routing/README.md). On 12 distinct source dialogues and paired original/target-removed catalogs, 96 actual local Inkling2 Mini forwards completed. Both orderings must match the annotated API or NONE. Target removal is a synthetic availability counterfactual, not a proof that no alternative API could help.

| Scope | Both-order exact /24 | Present correct /12 | Absent NONE /12 | False absent proposals /24 | Wrong agreed /24 | Lexical exact /24 |
|---|---:|---:|---:|---:|---:|---:|
| Full | 0 | 0 | 0 | 19 | 0 | 8 |
| Current marked user line | 1 | 1 | 0 | 17 | 2 | 12 |
| Adaptive single-turn current, multi-turn full | 0 | 0 | 0 | 16 | 0 | 10 |

Current context's sole agreement was on a multi-turn present case. Neither variant satisfies the registered +2, lexical or CPU-per-correct gates; both pass no additional false absence and no present regression (vacuous full baseline zero). Zero wrong agreement for full/adaptive is also vacuous for correct agreement. Lexical baseline scores higher but still has false proposals and is not authority. Full/current scoring CPU 2465.92/1517.37 s, tokens 9394/4902, wall 426.58/260.20 s. Adaptive 2422.01 CPU s, 9142 tokens, 418.79 wall s, derived from same measured forwards and not an extra model run. Entire process 689.78 wall s, 3986.99 CPU s, 7,967,140 KiB peak RSS. Lexical scoring CPU 0.006697 s (all presentations, excludes source load and model preparation). Model downloaded/verified and compiled earlier in X302, so no repeat setup allocation claimed.

All 96 source labels and restricted readouts audited; 72 scope-policy pairs checked. A copied receipt with altered target was rejected; original auditor's corruption count excludes this separate invocation. No raw dialogue, API arguments or tool execution published. The 12-dialogue sample is external to prior routing fixtures but model pretraining contamination unknown. Restricted one-token choice is not the official API-Bank execution evaluation. Do not tune on this fixture; next run the other pinned backend on unchanged prompts and investigate independent applicability checks with actual source argument evidence. No power.

[Report](report.json) · [Audit](audit.json) · [Readouts](inkling3.tsv) · [Rows](rows.jsonl)
