# X281: actual model reranking on a stronger specialist candidate pool

X280 found 88% top3 recall and 79.5% top1 exact on 200 table-disjoint
WikiSQL rows. That was candidate retrieval, not model reranking. Test the
frozen learned top3 + NONE_MATCHES (no gold injection) on a new hash
sample from the pinned official test parquet. Same source hash as X278,
same exact learned artifact (SHA
1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62).
Exclude all table IDs from X278's and X280's samples, using committed table
hashes and verify no overlap. Select 8 no-condition and 8 single grounded
equality tables using salt x281-learned-rank-v1: plus source row index.
No source answer-dependent candidate generation or choice; selection based
only on reported scope, table IDs and 1,100-byte prompt ceiling. First
eligible matching rows by salt, unique across strata, no outcome filter.
If insufficient distinct tables, abort without scoring. WikiSQL was
previously examined by this lab; new table-disjoint model comparison, not
new dataset. Do not tune from prior results.

Present actual Dory and Inkling the same X278 question/schema and four
shuffled options, with reverse ordering paired per case, 32 forwards each.
Baseline: learned top1, existing X61 lexical rule; uniform expected 8/32
correct choices; candidate oracle recall. Measure exact semantic released
queries, wrong releases, false result matches, correct and unnecessary
rejections, raw invalid tokens, both-order exact decision/correct release,
cost/RSS and prompt tokens. Additional fixed agreement-only model policy:
only when both restricted choices agree on the exact same non-null query
release it, otherwise abstain, including agreement on NONE_MATCHES. Report
both-order gate as coverage/correct/wrong vs learned baseline, not
calibrated safety. No gold available in deployment.

Primary gate same as X278, now against stronger learned baseline: >=2
additional both-order correct releases, no increase in wrong releases
across 32 presentations and >=12/16 both-order exact decisions. All
32 forwards/backend, 900 s timeout, no retries or paid jobs. No power
measurements. Include shared candidate rank time separately from model
process CPU and peak RSS; X280 fit/storage costs inherited.

Independent auditor reconstructs selection and both prompts, independently
enumerates learned ordinal rank using X280 audit, executes all candidate
and gold queries in parameterized SQLite; verifies model receipts, five
deliberate controls on changed typed slots, invalid text SUM and prompt
hash. Store source indices/hashes and slot arrays, not raw source text.
Reproduce using:
`python -m tools.x281_learned_rerank --source /tmp/wikisql-pinned/test.parquet --model /tmp/x280/model.pkl --workspace /path/to/models --output /tmp/x281`
then `python -m tools.x281_learned_rerank_audit --source /tmp/wikisql-pinned/test.parquet --model /tmp/x280/model.pkl --output /tmp/x281`.
