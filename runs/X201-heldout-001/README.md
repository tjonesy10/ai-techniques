# X201: exact-title bridge expansion improves complete multi-document support

**Verdict: all 4 registered gates pass.** On 7,404 eligible fresh HotpotQA questions, a no-training exact-title bridge heuristic recovers every annotated supporting sentence for 4,076 vs 3,374 for title-enriched BM25 at the 1,024-byte cap (+9.48pp), with 0.086% more actual selected bytes. Unlike hard paper section gating, adding a local graph edge does not irreversibly remove evidence. A simple diversity control contributes only +7 complete questions; graph gain is not explained by distinct-document anchors alone on this test.

## Design and provenance

[Preregistered protocol](../../docs/bridge-evidence-transfer-protocol.md), registration `f3a011ae968a2d75920f7b6a7f7a0593ce44596f`, implementation `a0889bcbc98245da99c08c2fb79be03fda461a33`. [HotpotQA paper](https://arxiv.org/abs/1809.09600v1), [publisher distractor validation](https://huggingface.co/datasets/hotpotqa/hotpot_qa/tree/1908d6afbbead072334abe2965f91bd2709910ab), CC BY-SA 4.0. Full 7,405 questions, 306,438 nonblank candidate sentences, 18,005 annotated facts. One question cannot map a supporting fact to a unique nonblank title/index coordinate, so 7,404 eligible; costs include all. 5,917 bridge and 1,487 comparison. Given candidate paragraphs already include gold documents plus distractors. No fullwiki retrieval or answer generation. At 1,024 B, oracle whole-sentence budget feasible for 7,381/7,404; 2,048 B feasible for all.

| Policy | Byte cap | Complete annotated support | All gold docs | Bridge complete | Comparison complete | Evidence F1 | Actual selected bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| flat | 1024 | 2629/7404 (35.51%) | 4756 | 1974/5917 | 655/1487 | 0.3446 | 7,330,894 |
| flat | 2048 | 4221/7404 (57.01%) | 6406 | 3192/5917 | 1029/1487 | 0.2540 | 14,794,234 |
| title | 1024 | 3374/7404 (45.57%) | 5139 | 2429/5917 | 945/1487 | 0.3773 | 7,357,682 |
| title | 2048 | 5059/7404 (68.33%) | 6468 | 3758/5917 | 1301/1487 | 0.2677 | 14,863,643 |
| numeric | 1024 | 3719/7404 (50.23%) | 5024 | 2613/5917 | 1106/1487 | 0.4085 | 7,418,071 |
| numeric | 2048 | 5416/7404 (73.15%) | 6397 | 4052/5917 | 1364/1487 | 0.2905 | 14,962,935 |
| rich | 1024 | 3529/7404 (47.66%) | 4867 | 2492/5917 | 1037/1487 | 0.3996 | 7,417,466 |
| rich | 2048 | 5211/7404 (70.38%) | 6188 | 3884/5917 | 1327/1487 | 0.2837 | 14,964,135 |
| graph | 1024 | 4076/7404 (55.05%) | 5799 | 3058/5917 | 1018/1487 | 0.4016 | 7,364,006 |
| graph | 2048 | 5607/7404 (75.73%) | 6787 | 4270/5917 | 1337/1487 | 0.2776 | 14,867,688 |
| diverse | 1024 | 3381/7404 (45.66%) | 5189 | 2435/5917 | 946/1487 | 0.3768 | 7,358,510 |
| diverse | 2048 | 5059/7404 (68.33%) | 6468 | 3758/5917 | 1301/1487 | 0.2677 | 14,863,637 |

Graph at primary cap gains 702 net, with 801 paired wins and 99 losses. Bridge subset gains 629 (41.05%→51.68%, +10.63pp); comparison gains 73 (63.55%→68.46%, +4.91pp). All gold document recovery 5,139→5,799. Graph active on 4,586 questions with 7,139 exact title-mention edges from 198,794 anchor/target title tests; inactive graph/title complete counts match at both caps. At 2,048 B graph gains 548 complete (+7.40pp), with actual bytes +0.0272%; F1 also improves, though alternatives have higher F1. Diversity alone shifts 38 wins/31 losses. Frozen X200 numeric 128-byte coefficients transfer better than the 16.5 KB richer domain-specific model (3,719 vs 3,529 at 1KB, both vs title3,374), despite rich winning in QASPER. Transfer comparison is descriptive, not a preregistered gain gate. Numerical model has better evidence F1 than graph but worse full annotated coverage, gold doc recovery and byte cost. Avoid hard coupling to heading semantics learned in one domain.

## Resource and audit

Single-process CPU system Python, pyarrow25.0.1, NumPy2.3.5, SciPy1.17.0, sklearn1.8.0 (no fitting). Shared index/feature build 21.783/20.159 s for all methods; title rank/select 0.155/0.141 s, graph anchor/edge/score/select time 0.835/0.766 s (in addition to title base feature), numeric2.562/2.330 s and rich3.332/3.048 s. Total all-method source→receipt 34.279/31.580 s; peak RSS216,912/216,908 KiB. Not standalone per-policy latency; no energy/dollar or full AI outcome measurement. Exact repeated source→score receipts. Independent source-coordinate reconstruction, X200 features and frozen linear logits, different token-phrase matching method, rank and bytes, annotation set coverage across all 88,860 policy-budget outcomes; 1,532,190 audited score values, 198,794 graph title checks, six deliberately corrupt receipts rejected. Audit28.786 s. Graph uses lexical title edges, not actual hyperlink graph or factual entailment. Annotator support is not exhaustive. More complete annotated evidence does not prove an answer or sound reasoning.

[Audit](audit.json) • [source pins](source-manifest.json) • [first timing](first-timing.json) • [repeat timing](repeat-timing.json). Recreate pinned X200 model JSON with [X200 procedure](../X200-heldout-001/README.md), download official validation parquet and card into local source folder. From repository root:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x201_run /tmp/hotpotqa /tmp/x200-local/first/model.json /tmp/x201-local/first
python -m tools.x201_run /tmp/hotpotqa /tmp/x200-local/first/model.json /tmp/x201-local/repeat
python -m tools.x201_audit /tmp/hotpotqa /tmp/x200-local/first/model.json /tmp/x201-local/first /tmp/x201-local/repeat /tmp/x201-local/audit.json
```
