# X180: exact lazy rowwise AdamW for sparse accesses

**Both mathematical and payload/time gates pass (16/16); Python overhead gate passes 8/16.** Rather than updating untouched lookup rows at every step, analytically materialize the skipped zero-gradient updates before access and at the checkpoint. On eight paired synthetic sparse-gradient cases and reversed arm repetition, all accessed pre/post weights and final p/m/v match dense rowwise AdamW to max absolute deviation 1.44e−15, while optimizer payload falls 45.1–82.4% and measured active optimizer time including checkpoint flush falls 42.9–87.2%. This is actual CPU NumPy float64 computation, not model training, Ember equivalence or wall-power evidence.

[Protocol](../../docs/lazy-row-optimizer-protocol.md) · [registration](preregistration.json). Registration 1847599a85b4757a78a936fe03b69175ae0a5fd7, freeze eb7831af88e443dc932a1974a46902e13e0cb815. Width32, 192 steps, two seeds, four sparse access strata. Dense momentum and row-second moment compared with lazy activated-row dictionary and approximate touched-only control. Same initial weights, sorted accessed rows and targets; actual gradient computed from each policy's current selected weight. Global-step bias correction, elapsed momentum and weight decay all preserved by analytical finite sum. Never-touched weights decay through checkpoint; activated states flush to global step. Output weights and all arrays kept local.

| Stratum | Payload reduction (range) | Lazy/dense active time ratio | Approx Python state size ratio |
|---|---:|---:|---:|
| 8,192 rows, 32 uniform per step | 45.08–45.82% | .403–.519 | 1.09–1.10 |
| 32,768 rows, 32 uniform | 82.38–82.42% | .128–.158 | .36–.37 |
| 32,768 rows, 128 uniform | 45.65–45.68% | .496–.571 | 1.09 |
| 32,768 rows, 128 hot/shift | 76.53% | .479–.556 | .48 |

Dense payload includes full momentum vectors, second-moment scalars and global step. Lazy payload includes touched momentum, second moment, per-row last step and global step; approximate Python footprint also counts the dict, keys, tuples and NumPy/Python object headers (shared integer objects may be overcounted). Thus a 45% tensor/state payload reduction can cost slightly *more* in interpreter state. Total process RSS 134,004/134,060 KiB aggregates all arms, not an isolated per-arm memory benefit. Active time includes initial state setup, per-step updates, recording and final flush, excludes input generation and writing audit files. All 48 arm runs total 15.280 and 15.677 s per full pass including setup/output. Approximate skip control is faster but differs from dense final weights by .118–.147 maximum absolute error (all eight cases), proving that simply skipping zero-gradient rows changes optimizer semantics.

Independent scalar per-row replay checks 73,728 row-steps (16 sampled rows ×192 steps ×3 arms ×8 cases), maximum error 7.77e−16; all arrays compared across dense and lazy, six corruptions rejected and exact repeated digests within each arm. 16/16 correctness and resource gates, 8/16 approximate Python footprint gate. No energy or USD. Next actual sparse-gradient lookup table in a tiny text model, comparing dense-gradient, sparse-gradient densification and exact lazy updates at matched initial weights and held-out loss. Need compact state storage, not Python dict scaling alone.

```sh
python -m tools.x180_run /path/to/first
python -m tools.x180_run /path/to/repeat --reverse
python -m tools.x180_audit /path/to/first /path/to/repeat /tmp/x180-audit.json
```
[Aggregate audit](audit.json).
