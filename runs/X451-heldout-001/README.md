# X451: external SQUALL question to durable report

Five of six frozen gates passed. The binary projection is not suitable for general analytics: it represents only 77 of 496 independently eligible human-authored queries (15.52%, versus the 80% gate). 360 lack a binary projection; another 59 select the wrong column/value. These are held rather than silently executed. Of 77 supported, 71 first-ranked plans are correct (92.21% conditional; 14.31% of eligible). Six explicit typed corrections recover all 77 supported, not the other 419. All 154 live SQLite reports match the source count or the one-row synthetic revision, old receipts are withheld, signature alteration is rejected, approval/report replay leaves state unchanged, and three corrupted trace controls fail. Exact repeat digest 81ca9f8f3345c17456062a97494addb93b0adacf69c213420f4d748205fea74b.

Source: [SQUALL](https://github.com/tzshi/squall), Shi et al., 2020; [paper](https://aclanthology.org/2020.findings-emnlp.167/); [WikiTableQuestions](https://github.com/ppasupat/WikiTableQuestions), Pasupat and Liang, 2015, CC BY-SA 4.0. Source hashes and eligibility in [frozen protocol](../../docs/persistent-worker-squall.md). Download pinned source bytes, not the upstream code:

```sh
curl -fsSL https://raw.githubusercontent.com/tzshi/squall/ee6dda91eacafd5ee800eb3fdc5d3a6575dc47e7/data/squall.json -o /tmp/squall.json
curl -fsSL https://codeload.github.com/ppasupat/WikiTableQuestions/zip/7d455a5a707b96341ef72aff9428749d443d8aa9 -o /tmp/wtq.zip
python3 -m tools.x451_squall_reports /tmp/squall.json /tmp/wtq.zip /tmp/x451-repeat
```

First run 2.000 s wall / 1.998 s CPU, peak process RSS 220,476 KiB; repeat 2.894 s wall / 2.892 s CPU, process cumulative peak 271,664 KiB. Each includes parse, all cases, SQLite and controls; excludes source download and file hash check. Not a neural comparison or power measurement. No actual human assistance; typed authority uses source annotation as a simulated response, not a learned or independently authorized user. The cohort is selected through a restricted annotated grammar and excludes source/answer disagreements. Original category labels are hashed in receipt trace. Actual original tables and questions are used locally; revision is synthetic. No new production authorization boundary.

Next: replace binary projection with a bounded schema-addressed plan catalog of real column/value identities, allowing explicit typed correction across schemas, with independently checked plan lineage and cardinality. Freeze a new disjoint external cohort. Do not tune binary thresholds or claim generalized performance from conditional accuracy.

Verification: corpus 3,816 records across 14 ledgers, preregistration and 55 resource pins valid, all internal Markdown links resolve, diff whitespace clean. Three new projection tests and four prior confirmation tests passed. Full regression 447 tests, 446 passed/one skipped. The optional ONNX/tokenizer dependencies were installed locally for regression only.
