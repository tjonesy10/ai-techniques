# X286: query-aware clarification with possible-world certificates

Frozen commit `d0ff0e4bba6d5e68b50f3a3e6a3a137cef434e0b`. [Protocol](../../docs/clarification-world-model.md).
64 synthetic typed linear-integer problems, eight families; 16 fixed model cases, two arms and orders, 128 actual forwards. No external language interpretation or actions.

Independent enumeration: 1,212 feasible worlds; 16 cases with a unique requested quantity but multiple feasible hidden states.
Gold actions: {'ANSWER': 16, 'CONFLICT': 8, 'ASK_X': 21, 'ASK_Y': 19}. State-count heuristic 29/64, variable diversity 53/64, exact query partition 64/64.

| Model/arm (restriction) | Exact /32 | Both orders /16 | False ANSWER | False CONFLICT | Correct asks | Raw invalid /32 | CPU s | Prompt tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 direct | 10 | 0 | 5 | 6 | 7 | 10 | 313.409 | 4,236 |
| dory1 witness | 10 | 0 | 5 | 6 | 7 | 22 | 385.412 | 5,524 |
| inkling3 direct | 9 | 0 | 3 | 3 | 8 | 31 | 1230.594 | 4,356 |
| inkling3 witness | 11 | 0 | 4 | 3 | 8 | 20 | 1538.059 | 5,900 |

Both-order sample exact baseline: {'action': 16, 'state': 7, 'diversity': 13}. Exact solver CPU 0.017760 s for all 64 typed fixtures (not comparable as language understanding).

- dory1: paired gains 0, regressions 0; gate False ({'gain': False, 'regressions': True, 'no_extra_false_answer': True, 'both_order': False}); whole CPU 702.555 s, wall 121.719 s, peak RSS 3,249,196 KiB.
- inkling3: paired gains 0, regressions 0; gate False ({'gain': False, 'regressions': True, 'no_extra_false_answer': False, 'both_order': False}); whole CPU 2772.278 s, wall 477.628 s, peak RSS 7,692,220 KiB.

Independent auditor reconstructed all partitions, labels, exact prompt hashes and receipts; eight corruption controls. The min/max witnesses identify unique vs variable q but do not themselves encode best clarification partition. First-token classification is not full model reasoning. Exact solver retains authority for supplied typed observations regardless of model gate. No power or paid compute.

Next: X287 state projection without enumerating every hidden world; X288 source-matched clarification in public dialogue.
