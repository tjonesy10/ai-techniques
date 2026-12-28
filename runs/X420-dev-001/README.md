# X420: counterfactual analytics answer checks

[Protocol](../../docs/wikisql-counterfactual-answers.md), published at c72a7706bf4f8128101b87b97c742f2c10cf6dc8 before measurement. Actual SQLite execution over the pinned X61 public WikiSQL tables and fixed archived learned proposals, not new model inference. Eight deterministic perturbations per source input.

| Grader | Accepted / 4,000 | Exact typed query | Nonidentical query |
|---|---:|---:|---:|
| Base answer only | 3,211 | 2,846 | 365 |
| Base + 4 row samples | 3,028 | 2,846 | 182 |
| Base + all 8 worlds | 3,014 | 2,846 | 168 |

All seven registered analysis gates passed, all exact plans retained, independent Python executor matched every comparison (36,000 paired outcomes), three receipt mutations rejected; exact repeat. Four row samples exposed 183/365 coincident wrong-slot matches, eight exposed 197/365 (54.0%). Mixed columns added only 14 distinct failures beyond row samples.

**Exploratory breakdown:** 158 of the 168 surviving nonidentical plans differed only in the COUNT column. In X61's non-null one-table grammar, COUNT of any column under the same predicate is equivalent; calling these 158 wrong answers would overstate the problem. Ten survivors had other plan differences, not demonstrated equivalent. After this post-hoc exclusion, eight probes distinguished 197/207 (95.2%) nontrivial wrong-slot base matches. This is not a registered metric, and real databases may have NULL, joins, keys and constraints that invalidate the equivalence.

Read-only candidate and reference query execution on each in-memory table; 72,000 SELECT queries total, with input table reconstruction per world. Whole initial generator CPU 4.935 s, wall 4.919 s including 2.033 s parser/setup. Base-only SQL execution+table setup 0.454 s, all nine worlds 2.517 s (sum of per-world costs; no separate early-stopping timing). Repeat subprocess generator + independent audit 10.26 s wall / 13.57 child CPU seconds, including startup and shared source parsing. No model compute, human labels, power or dollar costs. X61 costs remain separate. Counterfactuals are not a substitute for a known exact contract or trusted execution lineage. They are helpful when alternative expressions need semantic evaluation: prefer canonical equivalence rules first, then counterexamples for unresolved variants. Finite passing worlds do not prove general equivalence. Mutations can violate constraints absent from WikiSQL; gold reference might itself be wrong, and no live analytics workload was tested.

Reproduce from pinned source and original archive; see [X61](../X61-heldout-001/README.md) for parquet fetch. Restore X61 report with `cat runs/X61-heldout-001/report.part*.gz.b64 | base64 -d | gzip -d > /tmp/x420/x61.json`. Run `python -m tools.x420_counterfactual /tmp/x420/test.parquet /tmp/x420/x61.json /tmp/x420/receipts.jsonl` then `python -m tools.x420_counterfactual_audit /tmp/x420/test.parquet /tmp/x420/x61.json /tmp/x420/receipts.jsonl`. Compressed receipts contain source indexes, hashes, slot IDs and boolean outcomes only; raw source not redistributed. Expanded receipt SHA 06dfcb0bba475103801b84d51d0fde9ecd03d8d383c9552c667c494d6cfbe66b. Independent evaluator shares X61 source parsing and deterministic perturbation generation, but not SQLite and not the equality implementation.

Next: build an explicit equivalence/unknown policy for non-null COUNT and supplier-provided nullable schemas; verify with counterexamples when invariants change. Separately bind trusted gateway execution lineage to result receipts, rather than accepting self-reported SQL.

Repository verification: 3,601 records, 51 datasets, preregistration, regenerated findings/frontier/site and internal links valid; diff check clean. Full unit suite with temporary pinned onnxruntime/tokenizers: 377 tests, 376 passed, one skipped.
