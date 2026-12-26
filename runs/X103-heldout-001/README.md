# X103: TabICLv2 local CPU context budget

**Registered gate passes.** Actual 27,552,258-parameter frozen TabICLv2 (one estimator, CPU, no tuning) scored macro AUC 0.8582 at 128 support rows versus 0.8231 for strongest fixed traditional arm hist_gb (+0.0351). Two small external UCI slices, not a general tabular model or full benchmark ranking. [Protocol](../../docs/tabular-foundation-cpu-proving-ground.md) · [prereg](preregistration.json) · [assets](assets.json) · [summary](summary.json) · [receipt](receipt.json.gz.b64).

## Prediction quality

Macro average of two tasks and three fixed support seeds; test rows repeated across seeds, not independent draws. Accuracy and balanced accuracy at threshold .5; no threshold tuning.

| Labels | Prevalence AUC | Logistic | ExtraTrees | HistGB | TabICLv2 |
|---:|---:|---:|---:|---:|---:|
| 32 | 0.5000 | 0.7411 | 0.7786 | 0.7854 | 0.7843 |
| 64 | 0.5000 | 0.7605 | 0.8187 | 0.8238 | 0.8336 |
| 128 | 0.5000 | 0.7730 | 0.8131 | 0.8231 | 0.8582 |
| 256 | 0.5000 | 0.7927 | 0.8566 | 0.8594 | 0.8929 |

At 32 labels HistGB narrowly beats TabICLv2; at 128 TabICLv2 leads both individual datasets by 0.0178 on red Wine Quality (0.8033 vs logistic 0.7855) and 0.0157 on temporally held-out Bike Sharing (0.9131 vs HistGB 0.8974). At 256 its macro AUC is 0.8929 vs HistGB 0.8594. At 128 it nearly matches HistGB at 256 (0.8582 vs 0.8594) with half as many labels, not equal compute. Wine test 64/128 positive, bike 63/128; no label-based selection. Full per-seed and per-dataset scores in summary.

| Method, 128 labels | Macro balanced accuracy | Log loss | Brier | Median fit + cold batch (s) | Median batch per-row equivalent (ms) | Median warm batch (s) |
|---|---:|---:|---:|---:|---:|---:|
| prevalence | 0.5000 | 0.7243 | 0.2645 | 0.000045 | 0.000340 | 0.000008 |
| logistic | 0.6939 | 0.6390 | 0.2087 | 0.002590 | 0.002763 | 0.000184 |
| extra_trees | 0.7023 | 0.5799 | 0.1936 | 0.088378 | 0.050640 | 0.006618 |
| hist_gb | 0.7039 | 0.7459 | 0.2214 | 0.048422 | 0.008501 | 0.001010 |
| tabicl | 0.7221 | 0.5721 | 0.1874 | 0.465004 | 1.676895 | 0.206760 |

TabICLv2 fit+cold median 0.465s vs HistGB 0.048s, ~9.6× slower. Cold 128-row batch median 0.215s, ~1.68 ms/row equivalent (not single-row latency); loaded checkpoint 110,368,038 bytes. Training/context payload per 128-row support 12,288 bytes excluding objects/estimator/cache. Benchmark uses separate fits per context, no reuse of weights across fit instances. No general CPU memory comparison per method; combined candidate peak child 607932 KiB, repeat peak 613228 KiB. Candidate 23.851s wall/23.740s CPU; independent audit 1.203s; exact repeat 26.167s. No paid service, no watts.

## Verification and reproducibility

Independent stdlib CSV reconstruction of group/time split, test/support IDs, labels and metrics across 120 model-context receipts, 15,360 probabilities, six deliberate corruptions rejected. Separate candidate repeat identical compressed receipt, max probability difference 0. This independently checks the score/selection, not a separate TabICL neural implementation. SHA256 `429618e468d00bf8b8d94710abb827b3444403bc5e981f787feabc9f7392dd81`. Asset downloads and dependency installation/setup not included in measured candidate runtime. Exact pinned source and weight license recorded, no network/remote model calls; checkpoint loaded weights_only=True.

Source attribution: Cortez, Cerdeira, Almeida, Matos, Reis (2009), [Wine Quality](https://doi.org/10.24432/C56S3T), UCI CC BY 4.0; Fanaee-T (2013), [Bike Sharing](https://archive.ics.uci.edu/dataset/275/bike-sharing-dataset), UCI CC BY 4.0. Original distributions not redistributed. Read the source and license before running. Runtime used Python 3.12, torch 2.8.0+cpu, numpy 2.3.5, sklearn 1.8.0, scipy 1.17.0, pandas 2.2.3, psutil 7.2.2; [versions](runtime-versions.txt).

```bash
python runs/X103-heldout-001/fetch_assets.py /tmp/x103assets
git clone https://github.com/soda-inria/tabicl /tmp/tabicl-review
git -C /tmp/tabicl-review checkout 45026c212f5f9a8bdebfa9a052bee8356acf94c6
# Use a local Python 3.12 virtualenv with the recorded dependencies.
export PYTHONPATH=/tmp/tabicl-review/src
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python -m tools.tabular_context_cpu --assets /tmp/x103assets --manifest runs/X103-heldout-001/assets.json --out /tmp/x103receipt.gz --timing /tmp/x103timing.json
python -m tools.tabular_context_cpu_audit /tmp/x103receipt.gz --assets /tmp/x103assets --out /tmp/x103audit.json
base64 -d runs/X103-heldout-001/receipt.json.gz.b64 > /tmp/x103reference.gz
cmp /tmp/x103receipt.gz /tmp/x103reference.gz
```

## Decision and next step

Use this actual small TFM as a contender for predictive components, not as authority over exact state or SQL. At 32 labels simple HistGB already competitive; at larger label budgets the frozen TFM led but cost more. The next causal comparison is whether structured, as-of relational feature engineering helps the same TFM more than native graph context, and whether intelligently selected examples retain quality at smaller context. Include leakage controls, current weather limitation, unknown pretraining overlap, domain shift, out-of-distribution uncertainty and correction. No claim of learned cross-database generalization yet.
