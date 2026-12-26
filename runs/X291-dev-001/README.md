# X291: known-span routing into a typed memory slot

Frozen commit `81f00295ddbce1339be7cbbcc89d3ab6be85dd1b`. [Protocol](../../docs/sgd-slot-routing.md).
Original SGD pinned test shards 001–003, 169 source-annotated eligible turns across four services. Four distinct dialogues per service selected by registered hash, 16 cases, two prompt arms and two option orders. Both pinned backends completed 64 actual CPU forwards each. Service, active intent, gold span and gold-included four fields are supplied oracle inputs. This is not end-to-end slot extraction or world-model updating.

| Arm | Census lexical /169 | Sample lexical /16 |
|---|---:|---:|
| target | 81 | 7 |
| history | 123 | 11 |

| Model / context | Restricted exact /32 | Both-order /16 | Wrong agreement /16 | Raw invalid /32 | CPU s | Wall s | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| dory1 target | 12 | 0 | 0 | 0 | 269.702 | 46.279 | 3,202 |
| dory1 history | 14 | 1 | 0 | 0 | 298.634 | 51.033 | 3,588 |
| inkling3 target | 27 | 11 | 0 | 0 | 1103.539 | 190.043 | 3,374 |
| inkling3 history | 29 | 13 | 0 | 2 | 1202.059 | 206.145 | 3,762 |

- dory1: gains 1, losses 0, gate **False** ({'net_gain': False, 'regressions': True, 'both_order': False, 'beats_lexical': False}); whole CPU 571.136 s, wall 99.820 s, peak RSS 3,244,212 KiB.
- inkling3: gains 2, losses 0, gate **True** ({'net_gain': True, 'regressions': True, 'both_order': True, 'beats_lexical': True}); whole CPU 2308.587 s, wall 399.382 s, peak RSS 7,719,316 KiB.

Inkling passes the registered narrow development gate, while Dory remains highly order-sensitive (one consistent correct history case). Inkling history plus agreement yields 13 correct, zero wrong, three held, but the sample is only 16 and has no invalid/no-mutation cases. Lexical history is much cheaper; its full census improvement is 42 correct cases (81→123). No claim of overall model superiority, general memory precision, or authority; actual source text is not published. Validate on fresh disjoint test shards with no gold span or gold-injected options (X292). No power, paid compute, or tool effects.

Independent audit reconstructs all source annotation joins, 169 lexical comparisons in both arms, selected cases, 64 prompt hashes, and 128 actual token decisions; five controls. Recreate inputs from pinned source with `tools.x291_slot.prepare(source,out)` and copy the archived model receipts, then rerun `tools.x291_slot_audit`.
