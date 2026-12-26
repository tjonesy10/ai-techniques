# X315: actual matched Inkling source-only JSON generation

[Protocol](../../docs/bfcl-inkling-source-generation-protocol.md). First attempt interrupted ([abort receipt](../X315-dev-001/README.md)); all prompts retried without scoring partial output. 24 frozen X310 source-only BFCL prompts, no gold or baseline candidate values. Actual 24 Inkling2 Mini IQ1_S three-loop CPU forwards using the pinned runtime, same input as Dory. Matched development comparison; Dory outcomes known before freeze, not fresh transfer. Inkling generated valid/exact calls for 12/11 of 12 simple, and 12/8 of 12 live_simple, respectively.

| Fixed policy | Top1 /24 | Top8 /24 | Simple top8 /12 | Live top8 /12 | Case CPU s/correct top8 | Gates |
|---|---:|---:|---:|---:|---:|---:|
| agreement | 16 | 16 | 9 | 7 | 162.19 | 0/3 |
| dory | 20 | 20 | 11 | 9 | 32.80 | baseline |
| dory_if_valid_else_inkling | 21 | 21 | 11 | 10 | 36.08 | 2/3 |
| inkling | 19 | 19 | 11 | 8 | 102.05 | 0/3 |
| union | 21 | 22 | 12 | 10 | 117.95 | 2/3 |

No alternative met every registered acceptance gate. Do not add Inkling to the serving path on the basis of this matched development test. Each policy returns at most eight proposals; valid JSON is not authorization, and recall is not a verified action. The policy replay accounts for CPU on all cases and both models whenever invoked. Actual Inkling whole process: 1941.69 CPU s, 346.03 wall s, 7,789,788 KiB peak RSS; Dory per-case costs taken from the archived X310 run. No new Dory inference. First attempt partial case CPU 1457.44s was additional research cost; complete first-attempt process cost unknown. Retry-only profile is not total campaign cost.

Alternate object parser and typed matching audit verified 24 rows, 297 call and 702 field checks, then 700 cross-policy candidate checks; copied incorrect receipt flag rejected. Raw source dialogue and generated values omitted. No actual tools, paid compute or wall-power measurement.

[Model report](inkling3-report.json) · [Audit](inkling3-audit.json) · [Comparison](comparison-report.json) · [Hashed comparison receipts](comparison-rows.jsonl)
