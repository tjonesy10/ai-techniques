# X199: paper hierarchy reduces retrieval work, but hard gating loses evidence

**Verdict:** 3/4 gates. Hard three-section gating saves 44.81% of paragraph+section score evaluations and 12.04% of selected bytes at 4 KB, but loses 43 complete annotations out of 1,228 eligible questions (−3.50 percentage points), failing the registered 2pp noninferiority gate. Heading-enriched flat ranking is a better inexpensive starting point on this workload.

## Setup

[Preregistered protocol](../../docs/paper-hierarchical-retrieval-protocol.md), registration `8a6fd9e58b1f56d6b7fe737cc6d672bd13d83680`, implementation `2c88a6da09108a110923f68d02509ca2a28d3113`. Official [QASPER test v0.3](https://huggingface.co/datasets/allenai/qasper/tree/fdc9d8214fbab5dd782958601db4d678e6934a54) (CC BY 4.0 publisher card), open research paper QA [source](https://arxiv.org/abs/2105.03011v1). 416 papers, 1,451 questions, 19,817 nonblank paragraphs and 5,656 sections. Known paper, text-only paragraph retrieval; whole paragraphs in ranked order, equal byte budgets, hard gating top3 sections, heading and soft alternatives. Every question consumes work and bytes, including no-answer/unmappable evidence. Annotation census: 3,554 annotations, 366 unanswerable, 78 positive empty evidence, 494 positive unmapped (678 unmapped evidence strings including 456 explicit figure refs), 2,616 entirely mapped nonempty positives; 1,228 eligible questions, 214 only multi-paragraph references, 79 all-unanswerable. Gold reference match is exact whitespace-normalized source text; duplicate source text can have multiple coordinates (9 ambiguous evidence strings). Of eligible questions, 1,225 have some complete mapped annotation feasible within 4 KB and all 1,228 within 8 KB.

| Policy | Budget B | Any complete mapped annotation | Multi-only complete | Mean max evidence F1 | Selected bytes, all Q | Score evaluations | Rank/select s (first/repeat) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flat | 4096 | 662/1228 (53.91%) | 39/214 | 0.2135 | 5,262,710 | 67,455 | 0.228 / 0.176 |
| flat | 8192 | 827/1228 (67.35%) | 69/214 | 0.1822 | 9,376,946 | 67,455 | 0.228 / 0.176 |
| heading | 4096 | 690/1228 (56.19%) | 51/214 | 0.2224 | 5,306,062 | 67,455 | 0.211 / 0.230 |
| heading | 8192 | 869/1228 (70.77%) | 94/214 | 0.1900 | 9,545,574 | 67,455 | 0.211 / 0.230 |
| hard | 4096 | 619/1228 (50.41%) | 41/214 | 0.2306 | 4,629,303 | 37,226 | 0.096 / 0.082 |
| hard | 8192 | 680/1228 (55.37%) | 56/214 | 0.2169 | 6,281,012 | 37,226 | 0.096 / 0.082 |
| soft | 4096 | 689/1228 (56.11%) | 53/214 | 0.1979 | 5,679,601 | 87,049 | 0.262 / 0.247 |
| soft | 8192 | 901/1228 (73.37%) | 102/214 | 0.1613 | 10,972,564 | 87,049 | 0.262 / 0.247 |

At 4 KB, hard gating beats flat on 55 parallel questions and loses on 98; heading beats flat on 48 and loses on 20 (+2.28pp), +0.82% bytes at the same number of candidate evaluations. Soft hierarchy improves 27 complete requests but costs 7.92% more bytes and 29.05% more evaluations. At 8 KB, soft gains 74 over flat (+6.03pp) but consumes 17.02% more bytes; hard loses 147. Heading uses readily available structure without irreversible pruning. F1 and complete-reference recall diverge because F1 penalizes extra paragraphs: hard has greater F1 at lower complete recall. Both are reported; no metric switching. Hard subroutine time was 0.096/0.082 s vs flat 0.228/0.176 s, but common index building (all three representations) took 1.884/1.616 s and total process 3.660/3.111 s; not a per-policy end-to-end latency comparison. First/repeat peak RSS 243,428/243,424 KiB includes all policies/receipts.

## Audit and limitations

Exactly repeated ranking receipts; independent BM25 implementation reconstructs every source coordinate, score, candidate ranking, budget, selected set and normalized annotation coordinate mapping; 11,608 policy-budget outcomes checked, six corrupted receipts rejected. Audit 5.452 s, 142,280 KiB. Ranking costs count score evaluations, not equal FLOPs per unit; section scoring and paragraph scoring differ. No answer generation, semantic support or factual correctness tested, no 20 W or dollar claim. Enriched headings and soft ranking are descriptive alternatives, not replacements for the failed primary; next evaluate a separately registered train→dev small learned semantic evidence ranker, with no test-target optimization.

Aggregate [audit](audit.json), [source/implementation pins](source-manifest.json), [first timing](first-timing.json), [repeat timing](repeat-timing.json). Reproduce using the pinned v0.3 archive, README-test and card files, then run from repo root:
```sh
python -m tools.x199_run /tmp/qasper /tmp/x199-local/first
python -m tools.x199_run /tmp/qasper /tmp/x199-local/repeat
python -m tools.x199_audit /tmp/qasper /tmp/x199-local/first /tmp/x199-local/repeat /tmp/x199-local/audit.json
```
