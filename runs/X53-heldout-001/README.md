# X53: budgeted specialist portfolio on AG News

Registered e4edf56a5716f95ff5a765544983dee1258d4599; validation and code frozen at 1f061de1dbf160535d51156913bb0e27c9899e05 before fetching official test. 16,000 stratified selected training, 2,000 development, 7,600 public test. Exclude two exact normalized fit/dev overlaps (IDs 5171, 6530) from primary metric; 7,598 remaining. Clean and correlated artificial transposition mix, no text redistribution. Source test SHA 71de87ec66bc5737752a2502204dfa6d7fe9856ade3ea444dc6317789a4f13fb.

| Gate | Mix | Policy | Correct / 7598 | Rich calls | Actual median scoring seconds |
|---|---|---|---:|---:|---:|
| Primary | clean | cheap | 6782 | 0 | 0.104 |
| Primary | clean | rich | 6813 | 7598 | 1.520 |
| Primary | clean | cascade | 6782 | 0 | 0.106 |
| Primary | clean | random | 6782 | 0 | 0.109 |
| Primary | typo | cheap | 6723 | 0 | 0.102 |
| Primary | typo | rich | 6770 | 7598 | 1.508 |
| Primary | typo | cascade | 6723 | 0 | 0.102 |
| Primary | typo | random | 6723 | 0 | 0.108 |
| Secondary | clean | cheap | 6782 | 0 | 0.100 |
| Secondary | clean | rich | 6813 | 7598 | 1.440 |
| Secondary | clean | cascade | 6813 | 3603 | 0.738 |
| Secondary | clean | random | 6780 | 3603 | 0.749 |
| Secondary | typo | cheap | 6723 | 0 | 0.103 |
| Secondary | typo | rich | 6770 | 7598 | 1.475 |
| Secondary | typo | cascade | 6769 | 4331 | 0.895 |
| Secondary | typo | random | 6748 | 4331 | 0.926 |


Primary validation gate selects zero threshold, so **uses only the cheap model**. Clean: 6782/7598 vs rich 6813/7598 (0.408 percentage point gap), 0.106 vs 1.520s; passes registered 0.5 point, >=30% call-avoidance and elapsed criteria. It does not demonstrate a portfolio advantage. Noisy: 6723 vs 6770 (0.619 point gap), fails the quality tolerance. Cheap model compressed 641,787 B, rich 9,330,009 B; training 0.525 and 6.526s, both include feature extraction. Primary fit cost still includes both models to establish comparator/calibration. No full cost or power measurements.

Secondary (registered separately in validation freeze, before target): threshold 1.5, calibrated for approx 50% cheap validation coverage. Clean: 6813/7598 exactly matches rich count while calling rich on only 3603/7598 (52.6% avoided); median 0.738 vs 1.440s (48.7% faster); random same call count 6780. Noisy: 6769 vs 6770, 4331 rich calls (43.0% avoided), 0.895 vs 1.475s, random 6748. Adaptive selection adds 33 clean and 21 noisy correct over random at matched rich-call count. The two-model portfolio has higher storage and setup cost than rich alone, and smaller quality gap than cheap alone. Same accuracy count does not mean same correct examples. The clean primary simple baseline may be preferable depending on acceptable error tolerance; secondary demonstrates a useful measured tradeoff, not universal superiority. Compute timing covers vectorization, scoring and gate, median of three order-rotated actual paths; random includes hashing and sorting; no disk model load, reviewer, energy or end-to-end costs.

Independent verifier recounted 15,196 row receipts per gate, 2,000 dev per audit, 8 deliberate corruptions rejected per gate. Actual partial-route outputs match independently obtained all-model predictions exactly. Both primary and secondary raw receipt hashes reproduced from lossless archive fragments; all 4 exact base64 archives match original byte-for-byte. Public test not secret; synthetic text changes may occasionally alter names or meaning and aren't a new independent task distribution. No claim of general semantic reasoning or action authorization. Dataset license unknown, authors intend academic research use; raw text not committed.

## Reproduction

Fetch pinned train/test parquets from the [source card](https://huggingface.co/datasets/fancyzhx/ag_news/tree/eb185aade064a813bc0b7f42de02595523103ca4/data). Set OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1. Python 3.12.16, sklearn 1.8.0, numpy 2.3.5, pyarrow 25.0.1. Run evaluator train then test as documented in protocol. Copy frozen weights/manifest/dev archive to a second output directory and run test with --secondary. Verify each directory via verify.py TRAIN OUT TEST [--secondary]. To recover archived receipts without new scoring, run `python3 benchmarks/agnews_cascade/restore_receipts.py runs/X53-heldout-001 /tmp/x53-restored`; it checks both original raw receipt hashes. Restore output files for secondary are named *.secondary.jsonl.gz.b64. The archive excludes text, weights and external data.

Next: independently choose a richer semantic task with multiple specialists and monitor domain-specific accuracy at comparable cost. Compare actual cold start and memory footprint, and route based on verified competence rather than a single global margin.
