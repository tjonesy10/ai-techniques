# X200: compact train-only learned evidence ranker gains recall at narrowly missed byte gate

**Verdict:** 3/4 gates; primary rich model improves complete mapped evidence recall +6.125pp over heading BM25 (472 vs423/800), passes multi-only coverage and independent audit, but consumes 10.11% more selected bytes against the registered 10% maximum. No retroactive threshold adjustment. 128-byte numeric ranker gains only +1.25pp at similar bytes; 16,512-byte rich coefficients account for the additional improvement. Learned models are candidate retrieval, not verified answers.

## Design and provenance

[Preregistered protocol](../../docs/learned-paper-evidence-protocol.md), registration `4a6b28191affb0f9cdb7abb64a94963daa773887`, code freeze `ab99d5de65e23083415277dfd7a9524954eed27c`. Official [QASPER](https://huggingface.co/datasets/allenai/qasper/tree/fdc9d8214fbab5dd782958601db4d678e6934a54) train/development v0.3. Separate 888/281 paper groups, 2,593/1,005 questions. No matching paper ID or exact normalized full-text fingerprint across train/dev, no papers excluded. Fit only training labels: 1,861 usable questions, 3,055 annotated positive candidate paragraphs and 97,689 unannotated candidates; 732 with no mapped positive skipped. Unannotated is not proven irrelevant. Weights equal per training question; frozen feature transforms, two logistic rankers. Dev questions all contribute costs; 800 eligible (160 multi-only) from 1,291 entirely mapped positive annotations, 1,764 total; 261 positive unmapped, 49 empty positives, 163 unanswerable. 60 entirely unanswerable questions. Oracle feasible within 4096 B for 797/800, within 8192 for 800/800.

| Policy | Byte cap | Complete mapped evidence | Multi-only complete | Mean max F1 | Actual selected bytes (all Q) | Complete / 1000 bytes |
|---|---:|---:|---:|---:|---:|---:|
| flat | 4096 | 413/800 (51.62%) | 26/160 | 0.1998 | 3,671,895 | 0.1125 |
| flat | 8192 | 531/800 (66.38%) | 51/160 | 0.1696 | 6,669,571 | 0.0796 |
| heading | 4096 | 423/800 (52.88%) | 35/160 | 0.2063 | 3,699,939 | 0.1143 |
| heading | 8192 | 553/800 (69.12%) | 68/160 | 0.1745 | 6,776,384 | 0.0816 |
| numeric | 4096 | 433/800 (54.12%) | 37/160 | 0.1958 | 4,074,727 | 0.1063 |
| numeric | 8192 | 593/800 (74.12%) | 67/160 | 0.1574 | 8,161,312 | 0.0727 |
| rich | 4096 | 472/800 (59.00%) | 44/160 | 0.2090 | 4,074,039 | 0.1159 |
| rich | 8192 | 616/800 (77.00%) | 77/160 | 0.1638 | 8,158,264 | 0.0755 |

At 4KB rich wins 87 and loses 38 relative to heading, net +49; multi-only 44 vs35 (+5.625pp). Actual bytes 4,074,039 / 3,699,939 = 1.1011098× (registered maximum 1.10×). It delivers ~1.34% more complete requests per thousand selected bytes; not a broad efficiency win when inference/training are counted. At 8KB rich gains 63 complete requests, but uses 20.39% more bytes and has lower complete/byte and F1. Rankers consider all candidates, while BM25 omits zero-overlap candidates; dynamic budget/stop policy with genuinely separate calibration and target evaluation is open. The smaller numeric control loses efficiency per byte. The rich coefficients add hashed question-to-heading interactions, showing useful domain-specific basis for selection but not necessarily transfer to new genres.

## Measured compute and audit

CPU single-process, sklearn 1.6.1 / NumPy 2.2.6 / SciPy 1.15.3. Build/train features 13.878/14.467 s; numeric fit 0.667/0.709 s, rich fit 1.251/1.334 s. Dev feature extraction 3.800/4.136 s; heading rank/select 0.115/0.108 s, rich 0.436/0.553 s. Full all-method train+score+serialization 22.845/23.884 s; peak RSS 533,680/490,636 KiB (includes training rows and full receipts, not standalone serving). 46,545 dev candidates ×4 = 186,180 verified scores; 8,040 policy-budget outcomes; independent feature and source-label reconstruction for 100,744 training examples, weights and digest, linear score replay from exported coefficients, six rejected corruptions; model and prediction receipts repeat exactly. The auditor does not refit a second optimizer. Audit 23.299 s, 157,868 KiB. No dollar, energy or answer correctness claim. Official test was previously used in X199 but was not used in X200 fit or evaluation. Next transfer without any fitting to a distinct multi-document benchmark; distinguish learned structural prior from a graph-aware retrieval mechanism.

[Audit](audit.json) • [source/environment pins](source-manifest.json) • [first timing](first-timing.json) • [repeat timing](repeat-timing.json). Data, model coefficients and item receipts stay local. Reproduce with the official training/development archive and pinned dependencies:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x200_run /tmp/qasper-train-dev /tmp/x200-local/first
python -m tools.x200_run /tmp/qasper-train-dev /tmp/x200-local/repeat
python -m tools.x200_audit /tmp/qasper-train-dev /tmp/x200-local/first /tmp/x200-local/repeat /tmp/x200-local/audit.json
```
