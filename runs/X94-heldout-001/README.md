# X94 — subject-local adaptation

**Registered gate: failed.** Registered gate failed. At five labeled windows per activity, residual adaptation achieved 92.34%/97.24% mean subject accuracy (first/last), versus frozen ridge 94.14%/97.51%, frozen logistic 93.28%/97.12%, and bias-only 94.84%/98.59%. Residual beat logistic in 5/9 and 3/9 subjects, below the registered 6/9. At 20 shots, residual declined to 89.09%/96.37%; bias-only remained 94.69%/98.25%. Bias-only added 48 bytes (six float64 scores) versus 26,976-byte residual adapter, and modestly improved frozen ridge in both directions; exploratory comparator, not a validated general personalization result. Prefer frozen or bias-only before full adapter.

## Dataset and partition

Reyes-Ortiz, J., Anguita, D., Ghio, A., Oneto, L., & Parra, X. (2013). Human Activity Recognition Using Smartphones [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C54S4K. The archive requests attribution to Anguita et al., *A Public Domain Dataset for Human Activity Recognition Using Smartphones*, ESANN 2013. The current [UCI listing](https://archive.ics.uci.edu/dataset/240/human%2Bactivity%2Brecognition%2Busing%2Bsmartphones) gives CC BY 4.0; archived README has a noncommercial-use note. No raw dataset redistributed. Confirm terms before commercial reuse.

7352 training rows, 2947 test rows; 21 versus nine disjoint subjects. No exclusions. Each direction uses 1759 query rows; same query at all shot counts. Each support uses 6/30/120 labels. Archive SHA256: `c00b803081a5c797cd5e4b83700a9810b38d53d9d84e01917e090e1fdbc81031`. Six source member hashes in receipt/ledger. Original windows overlap by half; query row gap is not proof of nonoverlapping raw time series.

## Results (mean per-subject accuracy)

| Direction / labels per class | Frozen ridge | Frozen logistic | Local ridge | Centroid | Bias-only | Residual ridge | Wins vs logistic |
|---|---:|---:|---:|---:|---:|---:|---:|
| first/1 | 94.14% | 93.28% | 63.21% | 55.77% | 94.32% | 92.85% | 4/9 |
| first/5 | 94.14% | 93.28% | 82.51% | 74.04% | 94.84% | 92.34% | 5/9 |
| first/20 | 94.14% | 93.28% | 83.22% | 82.67% | 94.69% | 89.09% | 1/9 |
| last/1 | 97.51% | 97.12% | 65.32% | 61.63% | 98.24% | 97.80% | 6/9 |
| last/5 | 97.51% | 97.12% | 81.25% | 72.21% | 98.59% | 97.24% | 3/9 |
| last/20 | 97.51% | 97.12% | 85.74% | 75.57% | 98.25% | 96.37% | 1/9 |

Independent primal normal equations for support-space ridge and residual, source-file hashes and subject/row partition, independent centroid calculation and logistic refit, 63,324 exact predictions and six tampered receipts rejected; candidate rerun byte-identical. 3.314s candidate, 19.039s independent audit including six corruption controls, 3.725s repeat; cumulative child peak RSS 535040 KiB. Median five-shot update ~53.4 microseconds residual vs 11.8 microseconds bias on this host; payload 26976 vs 48 bytes per subject (excluding base and normalization). No energy.

The frozen ridge and logistic baselines were fit on 21 training subjects. The adapter never changes the shared weights. The global normalizer uses only training rows. Each support selection is supervised and class-balanced using the true labels. Same heldout subjects across both directions. The source [Bertinetto et al.](https://arxiv.org/abs/1805.08136v3) trains a representation across episodes; this experiment does **not**.

Limitations: Single official subject split on one scripted activity dataset. Support is selected with known labels; this is supervised personalization, not RL, online adaptation, or episodic meta-training. Adjacent windows overlap 50%; two-row buffer in class-filtered order is not verified session separation. Two directions share nine subjects and may share query/support observations across directions; no independent second dataset. Train-only normalization and fixed regularization; no tuning. Current UCI listing CC BY 4.0 conflicts with historic archive README's noncommercial term; this is research only, no original dataset redistributed; verify terms before commercial reuse. Model payload excludes normalization arrays and runtime. No measured energy.

## Reproduce

From repository root (Python 3.12.16, numpy 2.3.5, sklearn 1.8.0):

```sh
curl -fL 'https://archive.ics.uci.edu/static/public/240/human+activity+recognition+using+smartphones.zip' -o /tmp/har.zip
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/subject_adaptation.py /tmp/har.zip /tmp/receipt.json
python tools/subject_adaptation_audit.py /tmp/har.zip /tmp/receipt.json /tmp/audit.json
cat runs/X94-heldout-001/receipt.part*.gz.b64 | base64 -d | gzip -d > /tmp/frozen-receipt.json
sha256sum /tmp/receipt.json /tmp/frozen-receipt.json
```

Preregistered: f22001eadcd2f9d37217a50a194fc319a73c6ed7; frozen candidate/audit: d7d246b7ee820af505d6dc89d6029b4b0d767a9c. Raw receipt SHA256 `2faeb0c52602ac4709b6feee3a5964c618e72ddaf499f22faeea0194d9d47f7f`. Candidate and refit exact; floating point hashes may depend on runtime. No power or cost-in-dollars inference. Next: on a different group-heldout task, compare the frozen baseline, bias correction, and genuinely meta-trained representation with grouped support sessions.
