# X280: small learned candidate pool beats matched lexical candidates

Completed 2026-12-26 UTC. [Frozen protocol](../../docs/wikisql-candidate-pool-x280.md),
[registration](preregistration.json), [independent audit](audit.json).
Published freeze `16c6c13fcd1238b999fcf6244dfb61839ef3799e`.
X279's structural sampling abort was preserved; this new registration fixes
sample size to 100+100 distinct tables before any candidate scoring.
Exactly 200 source test tables distinct from every source train and
validation table; previously examined WikiSQL dataset, not fresh lab data.

## Results: exact typed gold in candidate pool

| Ranker | Top1 /200 | Top3 /200 | Top5 /200 | Top10 /200 |
|---|---:|---:|---:|---:|
| Lexical X278-first | 118 (59%) | 135 (67.5%) | 160 (80%) | 187 (93.5%) |
| Learned ordinal slots | 159 (79.5%) | 176 (88%) | 185 (92.5%) | 192 (96%) |
| Interleaved hybrid | 159 (79.5%) | 173 (86.5%) | 182 (91%) | 189 (94.5%) |

**Learned top3 improves recall by 20.5 percentage points at the same
three-candidate budget; both learned and hybrid pass the preregistered
80%/+10pp gate.** Learned alone is preferred to hybrid at every measured
K beyond top1. Top1 improvement is 41 additional exact logical queries.
This is retrieval, not verified execution or autonomous acceptance;
an incorrect candidate can still have a coincidentally correct output.

The sample deliberately balances two strata, not the real test mixture.
The large top3 gain is mostly zero-condition (53→91 of 100); equality
improves modestly (82→85). The original trained aggregation classifier
contains only labels NONE/MAX/MIN/COUNT; test includes 3 AVG and 1 SUM.
Those unsupported operations are retained in denominators. Learned pools
cannot retrieve those four gold tuples, motivating an explicit applicability
check or fallback rather than defaulting to a wrong operator. Top10 cannot
exceed that learned hypothesis space.

## Resource and cost

Reused exact locally fitted artifact 861,076 bytes (about 0.82 MiB);
fit CPU (including data preparation) 5.946 s, sklearn fit wall 1.001 s
from X279 receipt. No new training. Full test selection/setup 6.059 CPU s,
ranking 0.08746 CPU s lexical, 0.25729 s learned, plus 0.00452 s merge.
Hybrid charges both rankers plus merge (0.34927 CPU s). For K3 CPU per
covered gold candidate approx 0.65 ms lexical, 1.46 ms learned, 2.02 ms
hybrid, ranking only. Full-system cost also includes data preparation,
training, storage and downstream reranking/verification; model inference
not run, no comparison of actual overall wall power.

## Verification

Independent enumeration reconstructed 200 source row identities, all
600 ordered candidate pools, 24 stratum/pool/K counts, disjointness and four
mutated-receipt controls. Initial frozen audit failed a KeyError because
it enumerated all six aggregations while the frozen learned classifier
supports only four. Corrected auditor to enumerate only the classifier's
actual output alphabet, preserving all source rows, ranking/scoring and
gates unchanged; verified every original persisted pool against the
independent implementation after the fix. No candidate-generation rerun
or changed result. Original freeze and failure are retained.

[Full compressed per-row report](report.json.gz.b64) contains source
indices, hashes, exact typed labels and candidate ranks, no source text.
Rebuild via:

```bash
base64 -d runs/X280-heldout-001/report.json.gz.b64 | gzip -d > /tmp/x280/report.json
```

Regenerate the fixed specialist from the pinned X61 train/validation files
with the old fit command if model artifact is absent; verify exact SHA
from protocol before rerunning audit. The model file/vocabulary itself
is not published. No independent model replication.

Next: use the learned top3 pool on a prospectively selected distinct
external sample with actual Dory and Inkling and strong learned top1
baseline. It is not yet known whether a language-model reranker can add
value after improving candidate recall.
