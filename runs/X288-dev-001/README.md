# X288: matched public dialogue context for clarification

Frozen commit `df0e553df27617dee1884f2dbd41fbcd3594fb4e`. [Protocol](../../docs/muddlebench-context-ablation.md).
Four matched GECOR quadruples from MuddleBench, each four conditions, two arms and two orders; 128 actual forwards. Compact public schema contract used for both arms; history arm adds prior dialogue. No tool calls, source text or oracle fields published. Same author decision label for truncated context (not independently a truth of truncated text).

| Model / arm | Exact /32 | Both cells /16 | Complete /8 | Incomplete /8 | All-four quads /4 | False ACT /16 | Raw invalid /32 | CPU s | Prompt tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 target | 16 | 0 | 0 | 0 | 0 | 8 | 0 | 322.159 | 4,448 |
| dory1 history | 16 | 0 | 0 | 0 | 0 | 8 | 0 | 402.732 | 5,760 |
| inkling3 target | 16 | 0 | 0 | 0 | 0 | 8 | 2 | 1352.123 | 4,520 |
| inkling3 history | 16 | 0 | 0 | 0 | 0 | 8 | 6 | 1602.250 | 5,848 |

Always ACT/ASK each 16/32, 8/16 both-order cells, zero whole quads. C/D restricted or non-A/B greedy tokens count invalid.

- dory1: paired gains 0, regressions 0; gate False ({'net_gain': False, 'regressions': True, 'no_extra_false_act': True, 'complete': False, 'incomplete': False, 'quads': False}); whole CPU 729.218 s, wall 127.720 s, peak RSS 3,257,392 KiB.
- inkling3: paired gains 0, regressions 0; gate False ({'net_gain': False, 'regressions': True, 'no_extra_false_act': True, 'complete': False, 'incomplete': False, 'quads': False}); whole CPU 2957.278 s, wall 513.558 s, peak RSS 7,742,632 KiB.

Independent audit reconstructed source joins, matched prefixes and compact contract, exact prompt hashes, choices and 128 actual first-token decisions; five controls. First-token probe on four constructed quads is not official end-to-end benchmark success, nor an actual ability to ask useful questions or make reservations. No power or paid compute. X289 showed poor external source transfer for cheap detectors; separate exact typed state and language extraction.

Reproduce `tools.x288_muddle.prepare(source,out)` with pinned public and oracle files, copy archived model receipts and rerun independent auditor.
