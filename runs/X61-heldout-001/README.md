# X61 — typed table-query portfolio on a public held-out slice

[Protocol](../../docs/wikisql-typed-proving-ground.md), registered `cc1c11c593765e5f3fbdc8a83fd6b674e32528b0`, code frozen `b8fe8408bc76d571b8762111ef4a773884913935`, model frozen `073672201458d988a6948b99132890765a4ed32d` before test retrieval. Original source Zhong et al. [Seq2SQL](https://arxiv.org/abs/1709.00103v7), §§2–4 and Table 2, reviewed using alphaXiv PDF. Authors' full test 48.3% logical and 59.4% execution; **not comparable** to this restricted, content-enabled subset.

First 9,000 eligible train out of 9,624 scanned, 1,500 dev out of 1,615, 4,000 test out of 4,262 (1,213 scanned test tables). Source test table identities checked against all train and validation table identities; no overlaps. Restricted gold-scope filter: no WHERE or exactly one equality already grounded in question tokens and table cells; only 125 no-WHERE cases, 3,875 equality. Underlying original test includes 15,878 questions; this is not that full test. All candidate predictors get exactly the same question, header, typed cells, and grounded candidates, never the gold slots. No raw SQL evaluation or user database access.

| Policy | Scope | Eligible | Accepted | Exact logical | Answer matches | Answer match, wrong logical |
|---|---|---:|---:|---:|---:|---:|
| rule | one | 3875 | 3847 | 2500 | 2920 | 420 |
| learned | one | 3875 | 3875 | 2748 | 3110 | 362 |
| rule-select | one | 3875 | 3875 | 2578 | 2997 | 419 |
| gate | one | 3875 | 1765 | 1562 | 1615 | 53 |
| rule | none | 125 | 125 | 61 | 65 | 4 |
| learned | none | 125 | 125 | 98 | 101 | 3 |
| rule-select | none | 125 | 125 | 96 | 100 | 4 |
| gate | none | 125 | 89 | 76 | 77 | 1 |

**Learned selectors** improve exact logical accuracy from 2,561/4,000 (64.03%) to 2,846/4,000 (71.15%), +7.13 points. Learned WHERE and aggregation with lexical SELECT reaches 2,674/4,000 (66.85%); full learned answers 3,211 vs 2,985 lexical. The 365 logically wrong but answer-matching learned queries show why execution success cannot certify that the user's requested question was understood. Invalid types held for 28 lexical proposals; zero learned type-invalid in this slice.

**Frozen confidence gate fails:** threshold 1.5 selected by dev, 638 correct of 699 accepted (91.27%). Test 1,638 correct of 1,854 accepted = 88.35% at 46.35% coverage. 216 accepted wrong, 2,146 held. It misses the preregistered 90% accuracy target. No safe automatic authorization: even correctly executed read-only queries can return misleading answers. A human or an independently specified meaning contract remains necessary. We did not scope-route outside the gold-filtered evaluation subset; do not extrapolate to joins, inequalities, multi-condition or arbitrary natural language.

## Resources

- Model serialized 861,076 bytes; source-only refit reproduced SHA `1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62` and threshold/dev grid exactly. Only digest/config committed, not pickle.
- Train data preparation 3.716s, model fit 0.873s; test preprocessing 1.768s (includes source table overlap check); lexical scoring 0.248s, learned scoring 0.626s, ablation extra 0.158s; all four paths execution and metrics 0.127s. Local single execution, no timing confidence interval, input preparation shared; gate does not avoid learned inference. No measured wattage or dollar cost.
- Independent SQLite audit 3.070s, 16,000 query receipts, 7 corrupted controls rejected. SQLite uses generated columns/allowlisted aggregate and parameter-bound values, not model-produced SQL. Result hashes derived from sorted normalized multisets. Independent audit shares scope parsing and canonical representation; it independently executes and recomputes accuracy, not a second independently trained model.

## Reproduce

Download only the pinned parquet files (no arbitrary dataset script). Use sklearn 1.8.0/Python 3.12.16, one thread. Train SHA `f63bcb4475a01edc50c74f043adcb6e50e87bf07fcbeacd3f5d896e10fcae19b`; validation SHA `5570a066e243654b43f1d3725840cef69a9951a8c0ed6aedae8929df4a4110c4`; test SHA `a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e`. Check frozen model digest before test.

```sh
mkdir -p datafiles
for split in train validation; do curl -fL "https://huggingface.co/datasets/Salesforce/wikisql/resolve/6710d0435e1f8a8b16ecaef991ab6b3dc6108f76/default/wikisql-${split}.parquet" -o "datafiles/${split}.parquet"; done
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m benchmarks.wikisql.evaluate fit
curl -fL "https://huggingface.co/datasets/Salesforce/wikisql/resolve/6710d0435e1f8a8b16ecaef991ab6b3dc6108f76/default/wikisql-test.parquet" -o datafiles/test.parquet
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m benchmarks.wikisql.evaluate /tmp/x61-report.json
python3 -m benchmarks.wikisql.verify /tmp/x61-report.json /tmp/x61-audit.json
cat runs/X61-heldout-001/report.part*.gz.b64 | base64 -d | gzip -d > /tmp/x61-original.json
sha256sum /tmp/x61-original.json
python3 -m benchmarks.wikisql.verify /tmp/x61-original.json /tmp/x61-original-audit.json
```

Original expanded SHA `0d01e8c7b8885021a311b9ac54bb3c7ea5f3360e842991cbe9a8b21567411f1b`, restored byte-for-byte and independently audited again. No raw question/table text or weights committed. Next: a separately registered scope detector with ambiguous/unsupported questions and versioned schema contracts; test independent verification or clarification before exposing query answers, rather than tuning the same test threshold.
