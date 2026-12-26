# X156 — shared-table capacity sweep and packed layout control

**Both registered gates pass.** A shared 1,024-row N-gram table improves held-out loss across three new seeds at one-third lower table storage, relative to three separate 512-row tables. Packing the separate tables into one contiguous row preserves exact loss and final logical table digests. These are different operations with different memory implications.

[Registered protocol](../../docs/ngram-table-capacity-sweep-protocol.md) • [audit](audit.json) • [X155](../X155-heldout-001/README.md)

Actual tiny byte-level causal transformer training on the pinned WikiText-2 raw data, same three-block architecture, 384 steps × 8 × 64, three fresh seeds 53/67/79, two full seed-53 repeats. 20 fits, 3,932,160 total next-byte training predictions. 8,192 test and 4,096 validation bytes per fit from disjoint aligned windows excluding X155's chosen windows. Test text not used for training or selection. Four CPU threads in separate processes, shared environment.

| Arm | Test NLL ↓ | Val NLL ↓ | Table bytes | Parameter bytes | Optimizer bytes | Mean fit s | Mean peak KiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| separate | 2.23827 | 2.23959 | 98,304 | 475,264 | 950,744 | 3.498 | 508,336 |
| shared_512 | 2.25797 | 2.25774 | 32,768 | 409,728 | 819,664 | 3.362 | 513,356 |
| shared_768 | 2.24339 | 2.25101 | 49,152 | 426,112 | 852,432 | 3.749 | 506,683 |
| shared_1024 | 2.23349 | 2.23780 | 65,536 | 442,496 | 885,200 | 3.708 | 508,803 |
| shared_1536 | 2.23258 | 2.23645 | 98,304 | 475,264 | 950,736 | 3.837 | 510,208 |
| packed | 2.23827 | 2.23959 | 98,304 | 475,264 | 950,736 | 3.558 | 506,595 |

Shared-1024 paired test NLL changes −.00377, −.00712, −.00346 nats, mean −.00478; 33.3% less table storage, 6.9% fewer model parameter bytes, fit 6.0% longer (within the registered 10% tolerance). Peak process RSS essentially unchanged (+0.09%). The seed-53 repeat matches final model and data hashes and loss exactly. Exploratory 768 rows uses half the separate table storage with mean +.00512 nats and all three fresh seeds within .02; 512 rows mean +.01971, with one of three above .02, unlike X155 in which all three exceed .02. Equal-size shared-1536 has a slight quality advantage on average but not every seed. Do not promote exploratory 768 as though it were a preregistered win.

Packed and separate have exactly identical initial normalized table and model probe hashes, all held-out losses and final logical table hashes at all three seeds. Same parameter bytes; AdamW tensor step counters are eight bytes smaller packed. No storage advantage in model tensors, no measured SSD throughput. Physical packing does not share learned representations. Wider shared table changes hash collisions as well as representations, so causality attributable to sharing alone is not established.

Independent auditor checked all 20 receipts, source pins, disjoint windows, training starts, optimizer bytes and held-out loss sums, initial/final causal future perturbations, rejected eight corruptions. No independent reimplementation of neural gradients. Timings include training only, peak RSS includes framework and data; no inference resident memory, watts, dollars or frontier scaling conclusion.

**Next:** preregister the 768-row point on a larger held-out text/task workload; isolate collision assignments at matched row capacity before attributing benefits to representation sharing. Repeat packing parity using a storage access workload with real page reads before claiming serving gains.

Reproduce:
```sh
python -m tools.x156_run SOURCE OUT/separate-53.json separate 53
# all six arms and seeds 53,67,79; repeat separate and shared_1024 seed53
python -m tools.x156_audit SOURCE OUT
```
