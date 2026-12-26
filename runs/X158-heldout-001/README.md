# X158 — training-frequency reservation at equal shared table capacity

**All registered gates pass.** Reserving frequent byte pairs unique lookup rows reduces heldout loss by .01996 nats vs the same-size shared hash baseline and by .01739 vs three larger separate tables. It preserves the learned table size but adds a small sorted dictionary. This isolates row assignment at fixed shared capacity; it does not reproduce Engram, Chorus or PLE at production scale.

[Registered protocol](../../docs/ngram-frequency-collision-protocol.md) • [audit](audit.json) • [X156](../X156-heldout-001/README.md)

Same pinned WikiText-2 raw split and tiny three-block model, new paired seeds 83/89/97, fresh aligned validation/test windows disjoint from X155/X156 selections. 12 fits plus two exact repeats, 2,752,512 training byte predictions. Learned table rows identical across the three shared arms. Count adjacent bytes in the publisher training split only; 384 or 576 most frequent keys get unique sorted positions; all other keys including sentinel hash into the remaining rows. No source text or trained weights published.

| Arm | Test NLL ↓ | Val NLL ↓ | Table bytes | Dictionary bytes | All params + dict bytes | Train input occurrences sharing rows | Test input occurrences sharing rows | Mean fit + dict seconds | Mean peak KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| separate | 2.24451 | 2.21748 | 98,304 | 0 | 475,264 | 94.04% | 70.24% | 3.335 | 505,449 |
| shared_768 | 2.24709 | 2.22072 | 49,152 | 0 | 426,112 | 83.17% | 45.35% | 3.381 | 509,619 |
| reserved384 | 2.22712 | 2.20464 | 49,152 | 3,072 | 429,184 | 6.63% | 3.56% | 3.633 | 517,035 |
| reserved576 | 2.22215 | 2.19842 | 49,152 | 4,608 | 430,720 | 3.57% | 1.42% | 3.859 | 511,524 |

Primary 384: paired NLL changes −.02404/−.02062/−.01523 vs shared768, all improve, .01996 mean gain. Relative to separate, table storage −50%, all parameters + dictionary −9.7% (429,184 vs 475,264 bytes), all seeds better. Mean fit + dictionary 3.633 vs 3.381s (+7.4%, within 20% gate), and mean peak process RSS +1.5%. Dictionary overhead 3,072 bytes; mean optimizer tensors unchanged from shared768 (852,432). Occurrence-weighted collision rate on actual heldout input windows 45.35% → 3.56%, and no reserved key collides. This measures input pairs mapped to buckets with multiple distinct observed pairs, not the probability of a prediction error. Different row assignments change training signal and learned function; improvement is empirical rather than a theorem. Reserved576 exploratory: 1.42% heldout collision occurrences and stronger mean NLL 2.22215, but more dictionary/fit time; not promoted as primary.

Independent audit checked all 14 source/dictionary/parameter/loss/causal receipts and actual train/test input-pair collisions, rejected 10 corruptions, seed83 repeats identical final model and loss hashes. Measured CPU timings shared environment; RSS includes source arrays and framework, no inference RSS improvement shown, no watts or savings in dollars. No claim of perfect factual recall or general reasoning gains.

Next: compare frequent reservation with learned assignment or multi-hash membership at fixed storage; increase training horizon and token-level contexts. Measure actual serving memory and source-aware retrieval separately.

```sh
python -m tools.x158_run SOURCE OUT/separate-83.json separate 83
# four arms across 83,89,97; repeats shared_768/reserved384 as OUT/<arm>-repeat.json
python -m tools.x158_audit SOURCE OUT
```
