# X93 external heldout: soft-target distillation

**Registered gate: failed.** Registered gate failed. Clean mean accuracy teacher 96.07%, hard 87.45%, smoothed 86.54%, distilled 85.52%; distilled loses 1.93pp to hard and 1.02pp to smoothing, retains 89.02% of teacher (95% required). Masked teacher 62.90%, hard 55.37%, smoothing 54.37%, distilled 55.46%; masked guard passed but no strong gain over hard. Across same test cases and four fits, distillation turns 341 hard misses into hits and 651 hits into misses (clean); masked wins 844 and loses 829. Prefer direct student at this budget. Smaller parameter payload and faster warm batched inference than teacher do not establish matched quality.

| Model | Parameters (bytes) | Fit ms | Clean batch ms | Masked batch ms | Clean accuracy | Masked accuracy |
|---|---:|---:|---:|---:|---:|---:|
| centroid | 1664 | 1.76 | 4.491 | 4.166 | 59.06% | 49.56% |
| linear | 1768 | 329.82 | 0.337 | 0.312 | 76.58% | 53.86% |
| hard | 5608 | 533.18 | 0.549 | 0.489 | 87.45% | 55.37% |
| smooth | 5608 | 549.05 | 0.564 | 0.487 | 86.54% | 54.37% |
| distill | 5608 | 764.08 | 0.557 | 0.505 | 85.52% | 55.46% |
| teacher | 88168 | 2637.47 | 2.609 | 2.488 | 96.07% | 62.90% |

Batch = 4011 examples, median of three passes per fit, then mean across available seeds; centroid single fit. Fit excludes teacher prep for distilled student: add teacher fit 2637 ms + target construction 28 ms + student 764 ms = about 3429 ms from scratch, vs hard student 533 ms. Already-trained teacher incremental cost is about 792 ms. Payload 5608 bytes vs 88168 teacher (~15.72x reduction); direct hard student has identical payload and almost identical timing. Distilled clean batch ~4.69x faster than teacher but fewer correct outcomes. Nominal incremental distillation from an already-trained teacher recovers fit cost after roughly 386 warm batches (~1.55M classifications) if observed batch difference stays constant, **not** a matched-quality break-even. At those fixed settings no reason to distill instead of direct hard supervision. Timing noise (sub-ms calls), no cold start, no deployment overhead. Cumulative peak child RSS 71752 KiB; cannot attribute to each model individually.

## Data and verification

David Slate (1991), Letter Recognition [UCI dataset](https://archive.ics.uci.edu/dataset/59/letter), DOI [10.24432/C5ZP40](https://doi.org/10.24432/C5ZP40), CC BY 4.0. Official archive downloaded once; 15989 train and 4011 test (14939 and 3729 unique vectors, zero overlap). Group-based split is not the official first-16000/last-4000 split. Test labels not used in fit. The two test conditions share source rows and seed repetitions share a test set. Distillation clean losses exceed wins in aggregate; all four distilled clean scores lower than paired hard student. Per-class counts and paired decisions in summary.json. Mask-induced performance loss across all arms is substantial. Do not infer broad generalization.

Frozen protocol f15139707ef1559dccf407d5ba6c16196795f01a, code d2aa821665b7ef54327b683338777ec2c17c9fad. Independent CSV parser and split reconstruction, centroid recomputed from train rows, independent forward computation via einsum and separate scoring, 168462 predictions checked, five corrupted receipts rejected. Finite-difference gradient test 43 entries, max 1.0722686627495648e-10; full candidate repeated with byte-identical prediction receipt containing exact weight hashes (not independent retraining). No evaluated weights are committed; refit from pinned data and seed. Candidate 19.934s, audit 0.919s, repeat 21.786s. One BLAS thread, NumPy 2.3.5. Run raw payload captures IDs, outputs, model parameter bytes and hashes. Reproduce:

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/59/letter+recognition.zip' -o letter.zip
unzip -p letter.zip letter-recognition.data > letter.data
sha256sum letter.data
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/soft_target_distillation.py letter.data /tmp/x93-fit
python tools/soft_target_distillation_audit.py letter.data /tmp/x93-fit /tmp/x93-score.json
cat runs/X93-heldout-001/predictions.part*.gz.b64 | base64 -d | gzip -d > /tmp/x93-reference.json
cmp /tmp/x93-fit/predictions.json /tmp/x93-reference.json
```

Source Hinton et al. [Distilling the Knowledge in a Neural Network](https://arxiv.org/abs/1503.02531v1), §§1–2.1. This is a test of the objective, not the paper's neural network benchmark. Single external UCI letter feature-group split; same test rows across four seeds and synthetic masks, not four independent datasets. No unseen fonts proven, no external language/instruction task. Single fixed T=3 and alpha=.5, one teacher and student architecture, 60 epochs, not a sweep. Teacher logits generated on its training data; no heldout data used for supervision. No sparse text specialist, so addresses X77 concept but does not close planned language comparison. Per-batch warm timing noisy, model payload not host RAM; no power measured.

Next: test teacher transfer only on a new task with demonstrably useful teacher information (e.g. verified labels for otherwise unlabeled training examples), freeze a new comparison and a stronger specialist. Do not optimize T or alpha using this test split. X77 language/sparse specialist comparison remains open.
