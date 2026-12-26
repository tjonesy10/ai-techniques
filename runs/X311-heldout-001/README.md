# X311: joint tool selection and argument generation on fresh multiple-tool source

[Protocol](../../docs/bfcl-joint-tool-value-protocol.md). Pinned BFCL v3 multiple, 200 source cases; 23 eligible by structural preflight. New source split from the same benchmark; none of X136/X309/X310 used this split. Dory2.0-4B one-loop, actual 23 CPU attempts with greedy 96-token output cap, same X310 JSON runner. The model saw user text and 2–4 provided function schemas, not gold tool, candidate calls or answer labels. Baseline lexical tool ordering plus round-robin source-only field-aware argument beam. Combined prepend valid typed model call, at most eight. Strict typed allowed-value comparison separate from generation; 0 rows excluded for reference-shape mismatch (no inference cost removed). All six registered gates pass.

| Metric | Value |
|---|---:|
| Reference eligible | 23/23 |
| Schema-valid model calls | 22/23 |
| Lexical top-ranked tool correct | 20/23 |
| Model tool correct and schema-valid | 22/23 |
| Model exact joint call | 20/23 |
| Baseline top1/top8 | 4/7 |
| Combined top1/top8 | 20/20 |
| New/lost top8 successes | 13/0 |
| Case CPU seconds / correct combined top8 | 54.712 |

Actual inference process 1097.483 CPU seconds, 195.252 wall seconds, 3,333,148 KiB peak RSS. Case CPU 1094.169s model plus 0.079422s baseline. Case timing excludes model load and final verification; full process resource reported separately. Registered gates 6/6: coverage=pass, cpu_budget=pass, five_new=pass, half=pass, no_loss=pass, no_top1_loss=pass.

23 source manifests and readouts, 360 call checks audited using alternate JSON object parser and independent typed comparison; corrupted copied flag rejected. No raw prompt/model response/argument values archived. This is restricted single-turn single-call with supplied candidate schemas and primitive fields, not official BFCL or full-domain independence, no actual call execution, permission, paid compute or energy measurement. Schema-valid is not semantically correct.

Next independently test a domain outside BFCL and the source-backed verification/clarification boundary; compare Inkling under matched conditions without gold injection. Do not optimize prompts against the current fresh split.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Model process](dory1.receipt.json)
