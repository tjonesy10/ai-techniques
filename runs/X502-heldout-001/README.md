# X502: small shared routing scorer, inconclusive improvement

**4/5 frozen gates; do not adopt.** [Protocol](../../docs/swe-decision-cross-cluster-protocol.md), [preregistration](preregistration.json), freeze revision 65752eceda3ff8283d61d1308031ed7ec6eb3f5d (local prereg commit predates fit; remote publication completed before results commit). Source [preflight](../X502-source-preflight-001/README.md) verified 83 shards and bounded source group admission; the inadequate X501 sample was rejected without labels. Source data, extraction hashes and independent cohort records are reproducible. No upstream programs executed.

The study selects a publisher's *proxy gold winner* from candidate historical performance, not an observed future success probability or cost-sensitive action. 611 train, 83 independent tuning, 83 calibration and 197 independent test groups, one candidate configuration per normalized stem after exact/near-duplicate and history leakage exclusions. Test-only clusters are unseen file stems, not unseen subjects. Teacher/gold agreement 159/197 (80.71%). Uniform expected 36.55%; position-first 83/197 (42.13%). Calibration-selected subject history incumbent and soft-trained challenger frozen before test labels. All 12 head variants fitted with 12 weights and train-only normalization; no language model inference.

| Arm | Strict correct / 197 | Gold NLL | Gold Brier | Teacher CE |
| --- | ---: | ---: | ---: | ---: |
| Raw average | 135 | .750 | .427 | 1.117 |
| Shrink average | 135 | .823 | .460 | 1.048 |
| Subject shrink (incumbent) | 135 | .756 | .427 | 1.128 |
| Domain shrink | 136 | .753 | .426 | 1.128 |
| Lexical history | 121 | .915 | .515 | 1.123 |
| Gold-trained | 141 | .709 | .409 | 1.312 |
| Soft-trained (challenger) | 142 | .704 | .403 | 1.469 |
| Blend-trained | 142 | .705 | .405 | 1.369 |

Challenger 72.08% versus 68.53%, **+3.55pp**, paired group-bootstrap 95% interval **−1.02 to +8.12pp**. The interval includes zero, so the preregistered effect gate fails even though the observed effect clears +3pp. Gold NLL improves but teacher CE worsens after gold calibration: do not conflate targets. At ≥.9 score the soft head picks 65 including **6 wrong proxy choices**; the incumbent picks 16 with zero wrong (too few to establish low selective risk). Soft targets do not make confidence safe. Full per-cluster, candidate-count and fixed confidence results in [summary](summary.json).

## Resource and integrity
Five warmed per-group scoring passes using already-computed shared features: 985 calls/arm. Incumbent CPU .1194s, p95 .368ms; soft head .1227s, p95 .319ms; CPU per proxy-correct ratio .9775. Fit/tune/cal CPU 1.709s, no full-pipeline preprocessing or energy measurement, so no end-to-end savings claim. Simple baseline could compute fewer features, and timing noise is substantial. All 1,576 source-bound prediction receipts independently recomputed, 6,304 rehashed wrong-group, question, semantic and invalid-score mutations rejected. All reverse/cyclic score checks passed. Synthetic outer/header remap, tie, same question choice ordering and unexpected test labels tests passed. Exact feature regeneration and independently repeated development fit yielded byte-identical predictions; repeated held-out score matched non-timing results. [Repeat](repeat.json).

Gates: group admission pass; receipts, corruption, order/label firewall and repeat pass; proxy effect fail; gold NLL pass; scorer-cost pass. No deployment, no cost/frontier claim, no new loop sweep or weight surgery on the basis of inconclusive evidence. Next choose independent all-candidate verifiable outcome pairs (or source-separated programming tests); distinguish finding a better candidate from proving its result. A fresh, larger held-out study could test the weak effect without reusing these questions as test.

## Reproduce
See [X502 source selection](../X502-source-preflight-001/README.md), pinned shards and source-only preparer; no labels in feature extraction. Verify [feature digest](features.sha256) before fitting. Use one thread:
```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x502_fit.py runs/X502-source-preflight-001/shards.json /tmp/swe-x502-features/features.json.gz /tmp/swe-x501 /tmp/reproduction
# prediction.sha256 is frozen before score opens test gold.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x502_score.py runs/X502-source-preflight-001/shards.json /tmp/swe-x502-features/features.json.gz /tmp/swe-x501 /tmp/reproduction
python -m unittest discover -s tests -p test_x502_decision.py -v
```
The [archived predictions](predictions.json.xz) are losslessly xz-compressed original JSON bytes; SHA256 of decompressed bytes equals [frozen digest](prediction.sha256), written at [prediction freeze](prediction-freeze) before held-out evaluation. The running score utility uses gzip; re-compress the decompressed archive with gzip if replaying the scorer rather than the fit. No source text or label distribution is redistributed in result artifacts.

Full repository regression: initial default Python lacked pinned ONNX/tokenizer dependencies (five import errors; not X502 failures). Installed existing `requirements.txt` binary wheels into an isolated temporary dependency directory without modifying system Python; reran with one BLAS thread. **520 tests passed** in 12.293s. Corpus, preregistration, resource, Markdown and derived-artifact validators also passed. See [RouterEval source-format audit](../../docs/research-scans/2026-12-29-routereval-source-audit.md) for the next source-data constraint.
