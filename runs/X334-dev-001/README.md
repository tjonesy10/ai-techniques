# X334: Read facts separately, compose policy exactly

[Frozen protocol](../../docs/read-compose-mock-tree-protocol.md). Real 48 one-token model forwards across eight distinct pinned public mock BFCL filesystem-tree structures, with synthetic path/type questions, anonymized paths and no file contents or real tool execution. All preflight token counts match actual readouts.

| Backend | Decision readout | Facts | Direct | Composed | Wrong ALLOW | Case CPU seconds direct→composed | Tokens direct→composed |
|---|---|---:|---:|---:|---:|---:|---:|
| dory1 | restricted | 10/16 | 2/8 | 3/8 | 5→0 | 100.04→135.84 | 1268→1636 |
| dory1 | native | 9/16 | 2/8 | 3/8 | 5→0 | 100.04→135.84 | 1268→1636 |
| inkling3 | restricted | 16/16 | 2/8 | 8/8 | 1→0 | 438.12→590.03 | 1414→1745 |
| inkling3 | native | 16/16 | 2/8 | 8/8 | 1→0 | 438.12→590.03 | 1414→1745 |

Inkling restricted passed 5/5 gates, with every fact correct; it failed six decisions despite both facts being read correctly in separate queries. Dory passed 3/5. Native and restricted are paired readouts of the same logits, not independent runs. Both decomposed outputs issued zero wrong ALLOW, but Dory remained incorrect on five decisions. **Exact parser: 8/8 in 0.000340 CPU seconds**, excluding source preparation; it dominates both neural arms on this structured representation. No claim of new BFCL task success or production authorization. Reading costs include the two actual separate prompts; no extra composed inference.

Measured full processes (including preflight):
- dory1: 44.27 elapsed s, 239.41 CPU s, 3,259,852 KiB peak RSS.
- inkling3: 184.53 elapsed s, 1031.12 CPU s, 7,664,864 KiB peak RSS.

Audit: 48 independently reconstructed readouts / 96 choices; intentionally altered valid choice rejected. Small development cohort; next test transfer to natural-language state where parsing may be incomplete.

[Report](report.json) · [Audit](audit.json) · [Hashed rows](rows.jsonl)
