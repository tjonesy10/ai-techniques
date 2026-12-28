# X449: recorded human clarification improves bounded intent recovery

**Four of six gates passed.** On 152 actual recorded ClariQ clarification replies across 39 disjoint topics, the answer-only lexical ranker recovered 118 facets; a train-fitted full ranker recovered 121. Both outperform initial-request-only ranking (39), but the 3/152 improvement over lexical retrieval misses the frozen five-point gate. Top-two availability also misses its 90% target.

| Ranker | Top1 /152 | Top2 /152 | Top score ties | Topic-macro top1 |
|---|---:|---:|---:|---:|
| Sorted prior |39|78|152|27.09%|
| Request lexical |39|78|0|27.09%|
| Request-only fit |39|78|0|27.09%|
| Answer lexical |118|132|20|78.85%|
| Full fit |121|135|0|80.43%|

Full ranker top1 79.61%; lexical 77.63%; request-only 25.66%. Each heldout topic contributes one hash-selected question and one recorded response for each supplied facet. The source is crowdsourced and provides oracle candidate descriptions; this is bounded intent recovery, not open-world intent discovery. Because all competing facets share an initial question, request-only top1 is exactly one per topic even if its ordering differs. **Seven recorded replies are identical after normalization within their topic; only two were matched by the full ranker.** No classifier confidence or receipt proves user intent; require explicit clarification rather than choose arbitrarily or silently execute. Top2 covers 135/152=88.82% with mean three choices (including none) vs 5.105 full, 41.24% fewer options. The 17 excluded reference options would still require a correction path; no simulated or actual confirmation performed.

Fit 8,188 recorded training replies (34,318 candidate pairs) from 157 eligible topics. 30 training and 11 dev topics lacked a consistent multi-facet catalog; six training and one dev questions were incomplete/conflicting. No train-dev topic/normalized request overlap. No model labels in candidate features (unit test flips them), separate pair-set count matches, all exact receipt bytes reproduced. SHA-pinned original TSVs checked against raw revision, no source text redistributed. Source descriptions/answers are annotations rather than independently fact-checked factual claims.

Successful complete run 15.628 wall /15.608 CPU s, peak 413920 KiB; repeat 14.544 wall /14.512 CPU s, peak 424920 KiB. An initial attempt failed only when serializing a NumPy boolean; fixed type conversion and reran without changing the frozen analysis. Failed-attempt time unmeasured. Digest ec61099e49b9cd71f329a388f2f14e315ccc696c6a8e4d66bd7af389be7b415e. Cohort, recount, request gain, repeat pass; lexical gain and top2 coverage fail. No Dory/Inkling, external actions, paid compute, actual human interaction or power measurement.

**Next:** prefer the cheap answer-lexical comparator before a learned ranker. Capture explicit selection or free-text correction on a revision-bound catalog, including actual nonmatching and identical replies; only a real authorized actor can confirm, and state freshness must still be checked. These results do not imply model-free systems understand intent perfectly.

## Reproduce

[Protocol](../../docs/persistent-worker-clariq.md). Download publisher [train.tsv](https://raw.githubusercontent.com/aliannejadi/ClariQ/46885a544581a0af8aff0681d29e4971807e2912/data/train.tsv) and [dev.tsv](https://raw.githubusercontent.com/aliannejadi/ClariQ/46885a544581a0af8aff0681d29e4971807e2912/data/dev.tsv) to a local directory after checking applicable data terms; script verifies exact hashes.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x449_clariq.py --source /tmp/clariq-x449 --out /tmp/x449-result
python3 -m unittest discover -s tests -p 'test_x449*'
```

[Metrics](metrics.json), [receipts](receipts.json), [preregistration](preregistration.json).

Publication checks: corpus 3,810 records, preregistration, 55 pinned HF datasets, Markdown links, regenerated findings/frontier/site and git diff check passed. Three targeted tests passed; full suite passed 439 of 440 with one skip after restoring optional ONNX Runtime, ONNX and tokenizers dependencies.
