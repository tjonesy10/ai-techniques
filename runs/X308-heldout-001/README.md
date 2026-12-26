# X308: matched Inkling role binding and model cascades

[Protocol](../../docs/api-bank-inkling-role-protocol.md). Actual pinned Inkling 2 Mini IQ1_S three-loop, six-thread CPU, exactly the 48 enhanced-schema prompts from X306: 24 groups, opposite display orders. This tests the same supplied gold/swap/BOTH/NEITHER choices. Dory outcomes and timings are archived from X306, not rerun here. Offline proposals release only when both orders choose the same gold/swap candidate. Only the Inkling-first cascade passes its *local* gates against Inkling-first alone. It is still dominated by Dory alone after the anchor, so do not promote any new policy.

| Policy | Correct /24 | Wrong | Held | Replay case CPU seconds | CPU / correct | Prompt tokens |
|---|---:|---:|---:|---:|---:|---:|
| Deterministic anchor | 5 | 0 | 19 | 0.0007 | 0.0001 | 0 |
| Inkling schema alone | 11 | 0 | 13 | 3700.4490 | 336.4045 | 14470 |
| Anchor then Inkling | 15 | 0 | 9 | 3094.7099 | 206.3140 | 11988 |
| Anchor then archived Dory | 19 | 0 | 5 | 852.3601 | 44.8611 | 11632 |
| Anchor, Dory then Inkling | 19 | 0 | 5 | 1540.1354 | 81.0598 | 14350 |
| Anchor, Inkling then Dory | 19 | 0 | 5 | 3489.7084 | 183.6689 | 17122 |
| Anchor then joint agreement | 15 | 0 | 9 | 3947.0693 | 263.1380 | 23620 |

Anchor-first Inkling fails the full fallback adoption gate: 15/24 correct, 0 wrong and 9 held; archived anchor-first Dory 19/24, 0 wrong and 5 held. The archived Dory fallback has identical or better correct/held/wrong counts and lower CPU than every neural alternative; Dory-first plus Inkling adds no correct cases and costs 80.7% more CPU. Inkling-first then Dory also adds no cases over Dory and costs 4.09× as much. Replayed expenses sum actual per-row CPU and deterministic anchor CPU; do not treat cascades as executed dynamic wall times or peak RSS. The actual all-prompt Inkling run took 642.094 wall seconds, 3703.580 CPU seconds including model load, 7,987,584 KiB peak RSS; source setup 0.086225s CPU. Separately restored weights/runtime in 276.23/70.56 wall seconds (see receipt). Dory X307 actual selective execution measured 38 forwards, 19 correct, zero wrong, five held, at 37.19 CPU seconds per correct including setup/load; its boundary differs from this replay.

## Registered gates
- Anchor then joint agreement: 0/3 gates; lower_wrong=fail, nonincrease_cpu_per_correct=fail, preserve_best_correct=fail
- Anchor, Dory then Inkling: 1/3 gates; no_added_wrong=pass, nonincrease_cpu_per_correct=fail, two_more=fail
- Anchor then Inkling: 3/5 gates; cpu_budget=fail, eighteen_correct=fail, no_added_wrong=pass, no_wrong=pass, preserve_anchor=pass
- Anchor, Inkling then Dory: 3/3 gates; no_added_wrong=pass, nonincrease_cpu_per_correct=pass, two_more=pass

48 readouts, 24 matched opposite-order groups and 168 policy decisions/costs independently rechecked; deliberately corrupted copied outcome rejected. This is annotation-based forced choice with supplied candidates, not an end-to-end text-to-tool benchmark, actual permission, semantic proof or real effects. A swap can be semantically plausible. The new model is evaluated on matched prompts, not independent domain transfer; no power measurement or paid compute. X309 shows many source-only cases never have a correct candidate to rank; next evaluate actual model-assisted value generation without supplied answers (X310).

[Report](report.json) · [Audit](audit.json) · [Policy receipts](policy-rows.jsonl) · [Model process](inkling3.receipt.json) · [Restoration receipt](rehydration.json)
