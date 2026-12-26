# X277: typed memory query proposals and clarification

Completed 2026-12-26 UTC, local CPU. [Frozen protocol](../../docs/small-model-query-interpretation.md), [preregistration](preregistration.json), [audit receipt](audit.json). Exact GitHub freeze `4d0ddced658e510750380799ccbe44ced6c66e09`. No training, power measurements, or external effects.

## Outcomes

| Approach | Exact /24 | Both orders correct /12 | Wrong execution on missing fields /8 | Unnecessary clarify /16 | Invalid raw /24 |
|---|---:|---:|---:|---:|---:|
| Conservative deterministic rule | 16 | 8 | 0 | 8 | 0 |
| Dory raw | 10 | 3 | 3 | 1 | 6 |
| Dory restricted | 12 | 3 | 6 | 2 | 0 |
| Inkling raw | 17 | 7 | 4 | 0 | 2 |
| Inkling restricted | 17 | 7 | 6 | 0 | 0 |

Choice restriction eliminated invalid output tokens but **increased incorrect
execution proposals on deliberately underspecified requests** for both
models. Inkling beat the rule by one single-presentation exact choice but
lost on both-order robustness and unsafe proposal rate. It answered every
determinate request without asking for clarification under restriction, not
necessarily correctly. Dory restricted had one wrong query whose execution
value coincidentally matched the correct query. Syntax and result matching
are not semantic verification.

For restricted output, same typed choice across order reversal: rule12/12,
Dory3/12, Inkling8/12. Both models fail every adoption threshold (>=9/12
both-order exact, zero unsafe missing-field proposals, >=2 more both-order
exact than rule). The baseline abstained unnecessarily on four determinate
cases in both orders. Improve language interpretation without removing
the explicit required-field check; when ambiguous, request the missing field.

## Resource receipts

| Model | Case CPU s | Case wall s | Process CPU s | Process wall s | Peak RSS KiB | Prompt tokens | Case CPU s/restricted exact |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dory1 | 173.47 | 29.77 | 175.74 | 31.74 | 3,237,164 | 2,658 | 14.46 |
| Inkling3 | 736.97 | 127.14 | 739.36 | 130.11 | 7,800,320 | 2,684 | 43.35 |

The rule's total measured case CPU is 0.000406 s, noisy micro-timing and
not end-to-end production cost. Whole model receipts include load/runtime
overhead; source setup, compilation and independent audit excluded. Brief
test-process overlap during Inkling was interrupted; CPU time is the
primary cost, not a strict wall-clock performance comparison. No power
inferred. Wrong proposal count includes both orders, not distinct users.

## Verification and limitations

48 actual forwards, pinned community quantized weights/runtime using the
existing one-token probe; audit reconstructed all prompts and option
permutations, compared all 72 executable candidate results (three per
presentation) with independent SQLite, verified all 48 model rows and
five controls. The fixture has directly authored intended mappings;
offline reference judges can measure semantic mistakes but are not
available in production. No external data, no independent model replication,
and no claim about general structured-query accuracy. All inputs here are
synthetic. Reproduction commands are in the frozen protocol.

Next: candidate generation without a gold-injected option on real pinned
WikiSQL text/table tasks, with candidate recall, exact logical matching and
independent execution scored separately. Existing dataset was previously
examined in X61–63; fresh model evaluation is not an unseen lab dataset.
