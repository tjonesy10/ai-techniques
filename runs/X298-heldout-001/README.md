# X298: released LoopedWSP CPU specialists — both gates pass

The [frozen experiment](../../docs/looped-wsp-reference-protocol.md) ran the author's pinned sparse generic NumPy runner at R, 2R and 4R, with separately reconstructed dense attention/MLP nominal forward and independently computed truth. All 64 parity and 48 chain cases passed at all three depths; dense readouts agree in all 112, with zero maximum absolute nominal logit difference. The independent audit rechecked 112 cases, 336 sparse and 112 dense readouts, and a label-flip contradiction. Six invalid requests rejected by a separate typed gate, not by the neural net itself. Same result receipt bytes on rerun and repeat.

| Task | Exact nominal | Extended-loop exact | Total weights | Nonzero | Packed weights |
|---|---:|---:|---:|---:|---:|
| Parity | 64/64 | 64/64 | 24,766 | 8,227 | 38,249 B |
| Chains | 48/48 | 48/48 | 4,763 | 698 | 10,215 B |

Shared exact baseline timing 0.000661 s; released sparse nominal forward 0.3511 s (~531× slower). Dense nominal 0.3037 s; extra-loop forward 2.0702 s. Full process 2.75 s CPU, 2.75 s wall, 25,772 KiB peak RSS. Nominal comparison excludes preparation and model load for both, and includes reference contract checks; no hardware power or paid compute.

Important: those specific closed-form weights can execute known arithmetic with stable recurrence, but ordinary exact code is vastly cheaper here. It is not an open-ended language model or end-to-end AI memory. Use neural specialists only if later integration studies establish measurable advantages over classical tools. The actual source code/weights were downloaded from pinned MIT author repository (hashes in frozen implementation); no copied weights in this lab repository.

Initial report serialization stopped on a NumPy integer type; the sole code correction casts weight counts to Python integers. Case generator, scorers, labels, thresholds, and loops unchanged. All rows are identical to the initial run before serialization, so no test-dependent modification occurred. See [report](report.json), [independent audit](audit.json), [all rows](rows.jsonl).
