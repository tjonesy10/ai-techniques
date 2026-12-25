# X25: confidence under unseen domains

X18 calibrated a sparse classifier on known intent classes and generic out-of-scope examples. Does that confidence threshold transfer to a whole unfamiliar semantic domain? Can a separate unknown domain serve as a better calibration proxy? Neither routing nor abstention is permission to act.

## Frozen design

- Original CLINC150 dataset and taxonomy pinned to clinc/oos-eval commit 828f8093932c8fe6ca7936c3d2e52903b1c523de. Data SHA-256 36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0, domains SHA-256 b947b579d3b8e74b06f93b01083d8efaff2888b43a3e362533bd88a6e1211b3a. CC BY 3.0; no utterances republished.
- Ten deterministic splits: alphabetically sort the domain names; target = each domain in order; proxy = next domain cyclically. Exclude both domains from training, fitting X18 word-only TF-IDF + linear SVM (seed 42) on the remaining 120 intents (12,000 rows) each time. No examples from target domain used in fit or calibration. Same model in each paired comparison. Word-only chosen for manageable repeat-fit cost, not a general superiority claim.
- Standard score threshold: choose highest coverage on remaining 2,400 known validation utterances, subject to known accepted accuracy ≥95% and generic OOS rejection ≥90% (100 original OOS validation cases).
- Proxy score threshold: same, plus ≥90% rejection of 300 proxy-domain validation cases. Both use fixed thresholds -1e9, integer hundredths from -1 to 1.5 inclusive, and +1e9. Ties favor more correct known, more rejected generic OOS, then higher threshold. If none nonempty satisfies, reject all. Also report ungated predictions as lower-quality baseline. Freeze fitted model hashes and thresholds before test, commit calibration manifest.
- Each fold tests 3,600 known, 450 target-domain, 1,000 original generic OOS; excludes proxy test rows. Reuses X18 public test rows with new class exclusions, not a fresh independent holdout. Report all fold counts and pooled micro-counts; overlapping folds and repeated OOS mean no independent-sample significance claim.
- Primary: target-domain rejection recall and known coverage; report known selective accuracy, generic OOS rejection, false accept counts, train and inference time, compressed locally generated model bytes. Proposed usefulness gate: pooled target rejection ≥90%, known selective accuracy ≥95%, generic OOS rejection ≥90%, and compared with standard threshold at most 10 percentage point loss of known coverage. If proxy fails, retain negative result; report worst-domain target recall regardless. No tuning after test.
- Independently recount per-row persisted labels/acceptance bits using source taxonomy and frozen split; check exact row count, allowed label, gate nesting, and report consistency. Negative controls: missing row, withheld label as prediction, impossible gate ordering, altered aggregate. Same author, separate deterministic verifier, not independent peer review.
- CPU only, 10 model fits, no network inference, no paid services, no meter. Stop on checksum, shape, verifier mismatch or 5-minute practical calibration budget; preserve partial failure. No general open-world or authorization claim. Timings not energy.

Run (with verified dataset paths):
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 benchmarks/domain_shift/evaluate.py calibrate --data /tmp/clinc-data/data_full.json --domains /tmp/clinc-data/domains.json --cal /tmp/x25-cal
# Commit calibration.json before proceeding; locally generated model blobs remain local.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 benchmarks/domain_shift/evaluate.py test --data /tmp/clinc-data/data_full.json --domains /tmp/clinc-data/domains.json --cal /tmp/x25-cal --out runs/X25-dev-001
python3 benchmarks/domain_shift/verify.py --data /tmp/clinc-data/data_full.json --domains /tmp/clinc-data/domains.json --run runs/X25-dev-001
```
