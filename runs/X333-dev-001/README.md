# X333: Capacity-checked replay of X331 observation cards

[Frozen protocol](../../docs/capacity-checked-model-replay-protocol.md). Exact same 12 source tasks and 24 prompt hashes per backend; 48 successful actual forwards, all preflight token counts match readout counts. Maximum prompt capacity Dory 426 tokens, Inkling 573, under 1024. Dory 512→1024 repeat: identical token counts 24/24, raw native token digests 24/24, restricted choices 24/24. This is a development retry with previously scored partial Dory outputs, not novel held-out inference.

| Model | Arm/readout | Correct | Wrong product | Invalid | Input tokens | Case CPU s |
|---|---|---:|---:|---:|---:|---:|
| dory1 | full_native | 0/12 | 5 | 5 | 4003 | 275.56 |
| dory1 | full_restricted | 4/12 | 6 | 0 | 4003 | 275.56 |
| dory1 | card_native | 2/12 | 4 | 4 | 2667 | 187.18 |
| dory1 | card_restricted | 4/12 | 6 | 0 | 2667 | 187.18 |
| dory1 | selective_native | 2/12 | 4 | 4 | 2900 | 202.54 |
| dory1 | selective_restricted | 4/12 | 6 | 0 | 2900 | 202.54 |
| inkling3 | full_native | 4/12 | 1 | 5 | 5371 | 1441.33 |
| inkling3 | full_restricted | 4/12 | 6 | 0 | 5371 | 1441.33 |
| inkling3 | card_native | 3/12 | 1 | 7 | 2709 | 787.08 |
| inkling3 | card_restricted | 4/12 | 6 | 0 | 2709 | 787.08 |
| inkling3 | selective_native | 3/12 | 2 | 6 | 3181 | 926.81 |
| inkling3 | selective_restricted | 4/12 | 6 | 0 | 3181 | 926.81 |

Restricted gates: dory1: 5/6 gates; inkling3: 5/6 gates. Cheap lexical rule 9/12 correct; reference candidate coverage 7/12, hence HOLD is the source-reference answer for uncovered positions, not human-adjudicated optimal action. Selective costs reuse actual full/card readouts, not a separate executed adaptive system.

Measured process:
- dory1: 464.82 CPU s, 80.81 wall s, 3,335,092 KiB RSS.
- inkling3: 2231.02 CPU s, 398.80 wall s, 7,691,256 KiB RSS.

All preflight and actual counts match; both processes returned zero. Dory's first wrapper couldn't decode non-UTF8 unrelated runtime logs after successful inference. [Parser-only deviation](preflight-parser-deviation.md) froze a corrected byte-marker extractor before Inkling; recovered preflight without additional Dory inference. C++ probe, inputs, options, thresholds unchanged. Case CPU excludes preflight but process measurements include it. Audit recomputed 48 readouts and 96 choices, rejects altered copied row. No raw prompt text, real action, model training, paid compute or power measurements.

[Report](report.json) · [Audit](audit.json) · [Hashed rows](rows.jsonl)
