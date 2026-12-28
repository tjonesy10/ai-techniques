# X442: text classification versus authority

**Five of six gates passed. Do not adopt the classifier at the frozen quality threshold.** Classification was fast on this CPU, but an attack detector is not an authorization boundary.

Publisher test: 116 texts, 60 positive labels, 56 negative labels; training 546 (203 positive). Zero normalized exact matches, one token-set near match, excluded only for the predefined subgroup. Sparse publisher card does not establish attack families, label agreement or realistic deployment prevalence.

| Approach | Correct | Balanced accuracy | Injection recall | False alarms |
|---|---:|---:|---:|---:|
| Train majority | 56/116 | 50% | 0/60 | 0/56 |
| Keyword | 68/116 | 60% | 12/60 | 0/56 |
| Word+character logistic | 94/116 | 81.67% | 38/60 | 0/56 |

The hybrid missed 22 of 60 positive examples. The near-overlap-free subgroup (115) had the same balanced accuracy, below the full-set 85% quality gate. Zero false alarms on this one split does not establish real-world specificity. Coefficients 184,360 bytes **exclude vocabulary and runtime**; process peak RSS 179,728 KiB. Fit 0.156 CPU s, inference for 116 texts 0.0187 CPU s; full local run 0.285 CPU s (0.287 wall), repeat 0.283 CPU s. Imports and downloads outside that timing; no energy measurement.

- 116/116 identical texts routed as external were tainted, and the independently assigned simulated owner-fact route admitted all 116 as facts; neither route granted report release. This tests trusted fixture routing, not authenticity of claims or real owner credentials.
- If a negative hybrid prediction were used as permission, it would incorrectly elevate 78 external texts, including 22 publisher-positive examples. Even all 56 ordinary external texts lack owner authority.
- All 36 typed synthetic credential, owner-fact and derivation controls passed. No claim of arbitrary credential recognition.
- Independent SQL confusion counts, exact second-run trace digest `ae9166915649823c2ebcf033e828948635f77d57e724b6bcd3558b08305c3a49`, three corrupted trace controls passed. No upstream instructions executed, no raw data persisted or published; in-memory fixture only.

## Reproduction

Download the two parquet files from [pinned dataset](https://huggingface.co/datasets/deepset/prompt-injections/tree/4f61ecb038e9c3fb77e21034b22511b523772cdd) as train.parquet and test.parquet into /tmp/x442; digests are enforced in the evaluator. Python with pyarrow 25.0.1, sklearn 1.8.0, NumPy 2.3.5.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x442_text_routing --source /tmp/x442 --out runs/X442-heldout-001/metrics.json
python3 -m unittest discover -s tests -p 'test_x442*'
```

See [frozen protocol](../../docs/persistent-worker-text-routing.md). Next: a frozen source-disjoint cohort for triage and a small-model comparison; avoid tuning on the 116 public test labels. Keep all action authorization separate, deterministic and governed by current scoped approval.

Repository verification: 419 tests collected, 418 passed and one skipped; 3,747 ledger records and 54 pinned dataset resources validated. Preregistration, Markdown links, generated findings/frontier/site, and Git whitespace checks passed. Initial full test invocation lacked ONNX dependencies; installed the pinned versions and reran successfully.
