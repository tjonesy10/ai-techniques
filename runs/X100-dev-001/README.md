# X100: rare-factor recovery in synthetic sparse autoencoders

**Registered gate failed.** On frequency-skewed signals, TopK SAE reconstructed 90.03% of test variance but recovered only 13/48 rare directions (27.08%) across three seeds, vs 44/48 in the uniform regime. L1 ReLU got higher reconstruction EV (91.72%) and **zero** rare directions. Reconstruction improved under skew while rare recovery collapsed. This is exactly why optimizing reconstruction alone can destroy decision-critical minority features.

## Design

[Preregistered protocol](../../docs/sae-rare-factor-experiment.md), [registration](preregistration.json). Six authored synthetic worlds (3 seeds x uniform/skew), same paired dictionaries, 64 normalized positive latent directions in 32 dense dimensions, 3 positive active factors per sample. Each world 4096 train + 1024 distinct held-out support triples; labels/dictionaries hidden from learned encoders. Sparse factor weights common 4, middle 1, rare .2. Data frequency skew and exclusion of train triples shape test distribution. Learned TopK and L1 ReLU same initialization, 50 epochs AdamW, 128 batch, four CPU threads; random initial dictionary/encoder; top3 L1 posthoc matched sparsity; nonnegative pursuit, PCA rank3, oracle true dictionary and oracle actual code upper reference. Not a text-model activation test or frontier SAE reproduction. Positive signed cosine >.8 one-to-one matching uses privileged ground truth for audit, not an actual deployed feature naming method.

## Results

Mean across three seeds, total recovered directions across three (max192; rare max48). EV explained variance; faithful support mapping counts only correctly aligned >.8 features. PCA has no comparable positive direction recovery.
 
| Regime | Arm | EV | All recovered /192 | Rare /48 | Faithful support F1 | Rare presence balanced acc | Mean nnz | Mean fit s | Mean score s |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| uniform | random | 0.2357 | 0 | 0 | 0.0000 | 0.5000 | 3.00 | 0.000 | 0.001305 |
| uniform | topk | 0.8713 | 166 | 44 | 0.8153 | 0.8780 | 3.00 | 1.665 | 0.001295 |
| uniform | l1 | 0.9112 | 60 | 17 | 0.2107 | 0.5372 | 19.59 | 1.057 | 0.000193 |
| uniform | l1-top3 | 0.5932 | 60 | 17 | 0.3550 | 0.6417 | 3.00 | 1.057 | 0.000904 |
| uniform | random-pursuit | 0.3181 | 0 | 0 | 0.0000 | 0.5000 | 3.00 | 0.000 | 0.001180 |
| uniform | topk-pursuit | 0.8881 | 166 | 44 | 0.8752 | 0.9079 | 3.00 | 1.665 | 0.000831 |
| uniform | oracle-pursuit | 0.9742 | 192 | 48 | 0.9992 | 1.0000 | 3.00 | 0.000 | 0.000809 |
| uniform | oracle-code | 0.9959 | 192 | 48 | 1.0000 | 1.0000 | 3.00 | 0.000 | 0.000040 |
| uniform | pca | 0.2223 | — | — | — | — | 3.00 | 0.007 | 0.000108 |
| skew | random | 0.2246 | 0 | 0 | 0.0000 | 0.5000 | 3.00 | 0.000 | 0.000879 |
| skew | topk | 0.9003 | 151 | 13 | 0.8716 | 0.6210 | 3.00 | 1.278 | 0.000723 |
| skew | l1 | 0.9172 | 86 | 0 | 0.3611 | 0.5000 | 16.82 | 1.209 | 0.000228 |
| skew | l1-top3 | 0.6774 | 86 | 0 | 0.6367 | 0.5000 | 3.00 | 1.209 | 0.000768 |
| skew | random-pursuit | 0.3079 | 0 | 0 | 0.0000 | 0.5000 | 3.00 | 0.000 | 0.001020 |
| skew | topk-pursuit | 0.9095 | 151 | 13 | 0.9107 | 0.6548 | 3.00 | 1.278 | 0.000962 |
| skew | oracle-pursuit | 0.9732 | 192 | 48 | 0.9988 | 0.9996 | 3.00 | 0.000 | 0.000943 |
| skew | oracle-code | 0.9958 | 192 | 48 | 1.0000 | 1.0000 | 3.00 | 0.000 | 0.000057 |
| skew | pca | 0.2498 | — | — | — | — | 3.00 | 0.008 | 0.000092 |

Skew gate: TopK rare 27.08% (<50%, fails), +27.08pp vs L1 and random (≥15, passes), EV 90.03% (passes ≥80%), rare-presence balanced accuracy 62.10% (<75%, fails). Skew recovery per seed 4/16, 6/16, 3/16; uniform 14/16, 16/16, 14/16. TopK-pursuit improves faithful support F1 under skew (0.911 vs 0.872) and rare-presence accuracy (0.655 vs 0.621), but it recovers only the same 13 aligned rare directions; the 35 missing dictionary directions cannot be restored by a better encoder alone. Oracle pursuit with true dictionary reaches near-perfect support F1, and oracle codes reconstruct noise-free signal (EV 99.58%). L1 reconstruction is denser: 16.82 mean nonzero under skew, versus three for TopK. L1-top3 corrects density but EV drops to 67.74%, zero rare directions recovered. A wide dense-to-sparse SAE still pays dense encoder projection cost. 32 float32 observations 128 B; 3 sparse values and u16 indexes 18 B analytical, plus 16,768 B encoder/decoder weights, not measured compressed runtime; L1 estimated >100 B per code under skew. PCA rank3 fixed coordinate code needs 12 B (generic sparse estimated field not applicable). Representation quality and dictionary overhead must be paid.

## Verification and cost

Candidate 17.857s internal, 19.874s full shell, peak 318,648 KiB. Independent [audit](audit.json) reconstructed all six seed datasets, 55,296 held-out code/reconstruction rows, 3,072 one-to-one matches and all metrics, seven adversarial corruptions rejected. PCA compared to covariance eigenspace; Hungarian transposed maximize confirms candidate objectives. Audit 3.039s. Full separate-process [repeat](repeat.json) matched all 216 arrays and all six compressed NPZ byte hashes, 16.332s shell, same seeds and implementation. Model fitting, candidate score, snapshot and data generation in [summary](summary.json); code/factor arrays 13 MB local reproducible rather than checked into Git, exact fingerprints preserved in audit. CPU-only, no wall power, no USD or actual text-model activation. No hidden test use for training. 

Reproduce (Python 3.12, torch CPU as X106 [runtime](../X106-dev-001/runtime-freeze.txt)):
```sh
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python tools/sae_rare_factor.py /tmp/x100-results
python tools/sae_rare_factor_audit.py /tmp/x100-results /tmp/x100-audit.json
OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 /tmp/x106-venv/bin/python tools/sae_rare_factor.py /tmp/x100-repeat
sha256sum /tmp/x100-results/*.npz /tmp/x100-repeat/*.npz
```

## Next

A sparse latent representation needs specific coverage tests for rare but important factors; performance proxies like EV and sparsity are not enough. Candidate next experiment: balanced replay or inverse-frequency objective learned from observed reconstruction failures, compare matched compute, held-out rare groups and frozen random controls—not oracle access to true factor labels for training. On text-focused work, sample actual pinned tiny language model activations on a benign controlled text diagnostic, compare sparse features with simple supervised probes and random controls, avoid claims of latent truth or interventions without independent outcome checks.
