# X312: source-only first-turn joint tool and value transfer outside BFCL

[Protocol](../../docs/glaive-source-only-transfer-protocol.md). Pinned [Glaive function-calling-v2](https://huggingface.co/datasets/glaiveai/glaive-function-calling-v2/tree/e7f4b6456019f5d8bcb991ef0dd67d8ff23221ac) synthetic training corpus, Apache-2.0 declared; independent source, not secret or human-adjudicated. 24 source-only hash-selected first user prefixes, 12 each from one/two-tool cohorts, 36 distinct tool names. Dory1 actual CPU generation with same X311 prompt and 96-token cap, no gold tool/arguments or later assistant turns. Separate first-assistant reference parse: 0 callable, 12 no-call, 12 unscorable. The complete primary adoption gate fails because the registered strict JSON reference parser could not decode any of the 12 first-turn function-call strings. This is an evaluation-format failure and cannot establish model call accuracy. All 12 call-marker rows had a single-quoted arguments token where strict JSON expects a value; 11 of 12 outer payloads parsed as safe Python literals in a structural post-run check, one did not. Retain this negative run unchanged and register a separate parser-repair replay before scoring recovered values.

| Callable metric | Result |
|---|---:|
| Model correct tool, schema-valid | 0/0 |
| Model exact call | 0/0 |
| Baseline top1/top8 | 0/0 |
| Combined top1/top8 | 0/0 |
| New/lost top8 | 0/0 |
| Model explicitly holds on callable | 0/0 |
| CPU seconds per correct combined top8 | unknown/no correct candidate |

On 12 no-call rows, model explicit empty object 0, valid call proposal 11, invalid/nonempty other 1. Literal baseline generated candidate calls on 8/12. No-call reference is synthetic first-assistant behavior, not real permission or safety. It nevertheless exposes an important untested abstention boundary: 11 schema-valid proposals on 12 no-call annotations. Do not treat these as real-world invalid effects without independent judgment. Mixed candidates are not released actions.

Actual model process 645.864 CPU seconds, 111.835 wall seconds, 3,284,860 KiB peak RSS; per-case CPU includes all attempts including excluded rows, 643.223s model + 0.024317s source-only baseline. CPU per correct excludes model load and final checks. Gates 2/6: cpu_budget=fail, five_new=fail, half=fail, min_callable=fail, no_loss=pass, no_top1_loss=pass.

24 source/readout receipts and 0 callable candidate checks audited with alternate model parser and per-field typed matching; reference parser shared. Copied altered outcome rejected. No raw prompts, assistant responses or argument values archived. Restricted primitive fields, synthetic source labels, unknown pretraining overlap. No actual tool execution, paid compute or power.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl) · [Model process](dory1.receipt.json)
