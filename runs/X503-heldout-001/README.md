# X503: program test-priority scoring, no adoption

**No meaningful improvement.** [Frozen protocol](../../docs/swe-decision-program-priority-protocol.md), [preregistration](preregistration.json), published before fitting at b02fd32b280de5f922317d9260fe34582f0c5fcb. [Source-only audit](../X503-source-preflight-001/README.md): 197 distinct projects, 207 exact environments, 139,589 rows across 197 pinned shards; 27 held-out rows with exact normalized test overlap removed. 48 fit, 16 tune, 132 eligible held-out program families; 99,883 held-out unique selected tests after excluding the one ineligible family. One exact environment per family; no third-party code executed. The gold outcomes are the publisher's recorded pass/fail for each particular test. No local execution, cost, universal correctness or authorization claim.

At equal first-quarter test budgets (25,025 tests, 68,276 recorded failures in total), the development-selected objective+documentation logistic incumbent found 19,178 failures; the full source-conditioned 21-feature logistic found 19,232. Mean per-family failure recall **28.45096% → 28.51812%**, a +0.067 percentage-point change, paired group-bootstrap 95% interval **−0.248 to +0.419pp** (132 failing families). This misses the +3pp and lower-bound-positive gate. Hash ranking 25.0086%, objective length 28.1144%, objective-only selected descriptive 28.2440%; cheap language shape is competitive with source-code overlap. Do not select a different arm using held-out results.

Independent scalar ranking and source-bound label recount reproduced 2,112 family/arm orders and equal budgets; all 8,448 altered orders rejected. No security consequence or program-test execution exercised. Precomputed feature extraction 24.389s CPU, fit/tune 2.090s, median full test ranking 0.317s vs 0.352s; rank-only CPU per recorded failure ratio 0.900. Resource numbers do not include actual test execution and the baseline can avoid some full features. At fixed test counts, the challenger found only 54 additional recorded failures, essentially no macro-recall advantage. A first-quarter budget is illustrative, not a recommendation to omit remaining tests.

Five gates: family count, equal budget, independent ranking/recount/mutations, effect and rank cost. Four pass; effect fails. Keep incumbent; do not train on these test families or claim that simple overlap is causal program reasoning. The source filters out unevaluable implementations and examples no teacher predicted correctly. Exact description deduplication is not semantic deduplication. Next, stop tuning shape proxies and test on independently executable, project-separated fixtures with measured test durations or return to the distinct weight-space sufficiency track. Current results do not justify surgery on Dory/Inkling or deployment.

## Reproduce
Use Python 3.12, numpy 2.3.5, scipy 1.17.0, pyarrow 25.0.1, one BLAS thread; source hash and selection in the audit.
```sh
python tools/x503_program_preflight.py /tmp/swe-manifest.json /tmp/x503-source /tmp/x503-audit --fetch
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x503_program_priority.py features /tmp/x503-audit /tmp/x503-source /tmp/x503-run
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x503_program_priority.py fit /tmp/x503-audit /tmp/x503-source /tmp/x503-run
# Freeze prediction digest before opening held-out gold.
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x503_program_priority.py score /tmp/x503-audit /tmp/x503-source /tmp/x503-run
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/x503_verify.py /tmp/x503-audit /tmp/x503-source /tmp/x503-run
python -m unittest discover -s tests -p test_x503_program_priority.py -v
```
[Summary](summary.json), [per-family results](family-results.json.gz), [model and tuning](model.json), [feature digest](features.sha256), [prediction digest](predictions.sha256) and [independent verification](verification.json). Large full prediction/feature arrays are reproducible from source and not redistributed; no source text or raw target labels included. Feature/prediction hashes refer to canonical uncompressed bytes.

Independent repeat regenerated identical feature and full prediction digests. See [repeat](repeat.json).

Full regression: the clean cloud environment initially lacked pinned ONNX/tokenizer dependencies (five import errors unrelated to X503). Installed existing binary wheels from requirements.txt into an isolated temporary directory and reran: **523 tests passed** in 11.064s. Corpus (4,411 records), preregistration, resource (61 pinned datasets), derived artifacts and Markdown link checks passed. No paid resources or wall-power measurement.
