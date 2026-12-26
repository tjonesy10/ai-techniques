# X280: structurally feasible matched candidate retrieval

Follow the [X279 registered protocol](wikisql-candidate-pool.md) without
changing ranking, K, primary gate, model, source pins, input features, audit
method or stopping times. X279 was aborted before test scoring because the
zero-condition eligible stratum has only 119 distinct tables. This separate
prospective registration changes the sample limit/minimum to **exactly
100 distinct tables in each stratum**, still no table repetition across
strata and no overlap with train/validation tables; salt
`x280-candidate-census-v1:`. Neither scoring nor ranking outcomes from
X279 exist. This smaller design is justified by source scope, not accuracy.

Reuse the exact self-generated X279 model with SHA-256
`1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62`.
If lost, regenerate from the pinned training files and verify digest
before scoring (same version, single thread); stop on mismatch.
Preserve X279's fit cost and report new setup and ranking costs separately.
Use learned and hybrid top3 thresholds >=80% and +10 percentage points
versus X278 lexical top3, at exactly 200 sample rows, no tuning.
All candidate pools and four corruption controls independently audited.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
SHA=1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62
mkdir -p /tmp/x280
cp /tmp/x279/{model.pkl,fit.json} /tmp/x280/
timeout 180 python -m tools.x279_candidate_pool evaluate --source /tmp/wikisql-pinned --output /tmp/x280 --limit 100 --minimum 100 --salt x280-candidate-census-v1: --expected-model-sha "$SHA"
timeout 180 python -m tools.x279_candidate_audit --source /tmp/wikisql-pinned --output /tmp/x280 --limit 100 --minimum 100 --salt x280-candidate-census-v1: --expected-model-sha "$SHA"
```

The existing X279 scripts now expose sampling parameters with their old
defaults unchanged, rather than duplicate the ranking logic. X279 historical
source is pinned by its own freeze commit. Prior models' disappointing
reranking performance does not imply a new small-language-model accuracy
gain here; this tests retrieval ceiling only.
