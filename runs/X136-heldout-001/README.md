# X136: dynamic tool routing and abstention

**Result: hybrid retrieval improves ranking, but none of the three policies qualifies to release tool choices.** Correct selection from known schemas is a useful proposal, not intent verification, argument correctness, permission, or actual successful execution.

[Protocol](../../docs/dynamic-tool-routing-protocol.md) · [preregistration](preregistration.json) · [pinned files](assets.json)

## Sources and test

Pinned BFCL v3 user-contributed/curated [public dataset](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/tree/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda), Apache-2.0 declared, [primary ICML 2025 paper](https://proceedings.mlr.press/v267/patil25a.html). AlphaXiv title lookup found no result, so primary PMLR and OpenReview full paper were reviewed. The paper's AST checks include argument matching; this narrow experiment only ranks tool names, with abstention. No actual calls/source instructions executed, no raw queries or schemas redistributed; public data may include identifying details.

1,015/1,053 multiple entries and 828/882 irrelevance entries passed preregistered eligibility. SHA-ordered 128 calibration and 256 held-out entries per cohort, 768 total; 2,462 schema positions. Among 242 unique calibration function names and 413 test names, 184 overlap. No label training; known schema TF-IDF corpus transductive across splits. This is not novel-function-only evaluation; public training overlap unknown. Function descriptions and names/top-level parameter descriptions are input; all methods get the same query/catalog.

| Method | Test top1 on 256 relevant | Top3 | Correct accepted | Wrong accepted | Irrelevant rejected |
|---|---:|---:|---:|---:|---:|
| Word/char TF-IDF | 214 (83.59%) | 253 | 0 | 0 | 256 |
| MiniLM-L6-v2 quantized | 225 (87.89%) | 254 | 0 | 0 | 256 |
| Equal-score hybrid | 230 (89.84%) | 254 | 0 | 0 | 256 |

Hybrid +6.25 percentage points vs lexical is above the registered ranking threshold; model alone +4.30pp is below. None achieved the calibration minimum of 25 accepted cases, >=90% precision and >=90% irrelevance rejection at any chosen top-score threshold. All therefore hold every test request; 100% irrelevance rejection is **vacuous** and no precision value is defined. Zero autonomous release, no claim of successful screening. Hybrid leaves 26 relevant top1 errors despite known candidate set.

## Cost and limitations

Actual 23,026,053-byte quantized model plus tokenizer, one CPU thread, same X99 MiniLM checkpoint. Candidate scored all 768 queries with 2,462 tool schema occurrences. Lexical vectorizer fit/transform/matching took 1.637 s. MiniLM setup 0.109 s; schema encoding 63.140 s, query encoding 10.453 s, pair scoring 0.0025 s; 4.96 MB vector payload, 1 truncated schema and 8 truncated queries. Full run 75.873 s, 533,368 KiB peak. Cold candidate all-arm cost per correct released result undefined because zero released. If assessing ranking only: model and hybrid quality gain must justify costly dynamic schema encoding; stable catalogs may amortize build but this is not measured. No wall power, remote API charges or cost-per-token claims.

## Reproduce and next steps

Download listed files from the six URLs and verify all SHA-256 values. Run with locally permitted environment (Python 3.12.16, NumPy, scikit-learn, ONNX Runtime CPU, tokenizers). No unreviewed benchmark execution or tool calls.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
python -m tools.x136_run /tmp/x136-assets /tmp/x136-out runs/X136-heldout-001/assets.json
python -m tools.x136_audit /tmp/x136-assets /tmp/x136-out runs/X136-heldout-001/assets.json
python -m tools.x136_run /tmp/x136-assets /tmp/x136-repeat runs/X136-heldout-001/assets.json
cmp /tmp/x136-out/receipt.json /tmp/x136-repeat/receipt.json
cmp /tmp/x136-out/scores.json /tmp/x136-repeat/scores.json
```

Independent auditor reselected eligible IDs, checked all 7,386 method score positions/fusion, exact rank and calibrated threshold decisions and all six intentional corruptions; it does not independently reimplement inference. See [summary](summary.json) for repeat timing. The next important step is to separately test argument grounding and task ambiguity against unseen requests, including a cheap extractive baseline and compact reader. Better tool ranking can only propose candidates to the formal verification/authorization boundary.
