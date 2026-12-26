# X171: rowwise table optimizer-state compression

**Both registered corpus gates pass.** A simple rowwise AdamW second moment retained next-token quality in the tiny shared reserved-table architecture while reducing table optimizer tensor bytes by 46.875%. Total optimizer tensor bytes fell only 5.96%; measured process RSS did not materially decline. This is not Ember, a sparse optimizer or evidence of frontier-scale training savings.

[Protocol](../../docs/shared-table-optimizer-protocol.md) · [preregistration](preregistration.json) · [source](source-manifest.json). Registration `1f4c464a3da604ec42bf82bfa78668f642a98e80`; frozen implementation `52adb65ac6264ef5d0f19e284056b3a011982bcc`. Two reused text corpora (WikiText-2 and TinyShakespeare), new disjoint 64 validation and 128 test windows per corpus, fresh seeds 193,197,199, matched initialization and 512 steps of 512 predictions per fit. All arms share the same 773,248 parameter bytes plus 9,216 dictionary bytes. 98,304 table parameter bytes. Backbone stays ordinary AdamW; table full AdamW vs rowwise second-moment AdamW, and exploratory elementwise/rowwise Adagrad. Independent scalar formula probes checked before training.

| Table optimizer | Wiki mean test NLL | Shakespeare mean test NLL | Table optimizer tensor bytes | Whole optimizer tensor bytes |
|---|---:|---:|---:|---:|
| Dense AdamW | 4.79800 | 4.33084 | 196,608 | 1,546,700 |
| Rowwise AdamW | 4.79377 | 4.32846 | 104,448 | 1,454,540 |
| Elementwise Adagrad | 4.86351 | 4.35274 | 98,304 | 1,448,396 |
| Rowwise Adagrad | 4.85931 | 4.35373 | 6,144 | 1,356,236 |

Table AdamW retains one scalar Python step counter outside measured tensor bytes (logical eight-byte scalar recorded separately); full optimizer tensor size includes PyTorch backbone state tensors. Rowwise AdamW's three paired differences: Wiki −.00467, −.00353, −.00447; Shakespeare −.00665, +.00387, −.00435. All six within registered .02-nat margin, five improve. Both corpora pass quality, byte, initial mean-time and exact-repeat gates. Adagrad, while reducing state further, is worse at the fixed learning rate; cannot claim that changing optimizer family is free. No LR tuning on either corpus.

| Scope | Dense mean fit s | Rowwise mean fit s | Dense mean peak RSS KiB | Rowwise mean peak RSS KiB |
|---|---:|---:|---:|---:|
| Wiki | 5.277 | 5.871 | 335,360 | 335,336 |
| Shakespeare | 5.882 | 5.377 | 326,705 | 327,119 |

Dictionary construction mean 0.062/0.053 s Wiki and 0.024/0.023 s Shakespeare; time gate includes dictionary. Repeat paired fit times Wiki 5.490/5.193 s, Shakespeare 9.404/21.764 s. The latter is strong evidence of shared-machine timing variability; **no reliable speedup**. No meaningful process RSS reduction. State savings are measured logical storage, not reserved allocator memory, training activations, disk checkpoint or energy. At larger tables the fraction of optimizer state attributable to table parameters may be different; do not extrapolate this tiny result.

28 fits (24 main + four repeats), 7,340,032 prediction targets including repeats. Independent auditors validate pinned arrays, initialization parity, table/whole tensor dimensions, disjoint windows, exact loss sums and scalar probe at 12 snapshots; main/repeat checkpoint digests, losses and heldout receipts exactly agree. Eight deliberate corruptions rejected per corpus. Neural forward is not independently reimplemented. All code and aggregate receipts are local-derived; no raw text, vocab or trained weights are published, and watts remain unmeasured.

Reproduce per corpus using pinned prior arrays:
```sh
python -m tools.x171_audit probe
# for each seed 193,197,199, and four arms:
python -m tools.x171_run wiki /path/to/wiki/a runs/X160-heldout-001/tokenizer-a.json runs/X171-heldout-001/wiki/adamw-193.json adamw 193
# Repeat seed 193 for adamw and row_adamw as <arm>-repeat.json.
python -m tools.x171_audit wiki /path/to/wiki/a runs/X160-heldout-001 runs/X171-heldout-001/wiki
# Shakespeare: use corpus shakespeare, X165 prior and corresponding arrays/output.
```

[Wiki audit](wiki/audit.json) · [Shakespeare audit](shakespeare/audit.json).
