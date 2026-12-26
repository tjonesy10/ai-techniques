# X161 — persistent research claim board on actual lab records

**All registered gates pass.** A real evidence task substrate now verifies typed research comparisons and automatically invalidates dependent claims when relevant records arrive, change or disappear. A point-only cache can silently retain an obsolete frontier claim even though the point itself did not change. The dependency-aware board avoids every such stale release.

[Registered protocol](../../docs/research-claim-board-protocol.md) • [audit](audit.json) • [SYS-D compound architecture](../../docs/evidence-first-compound-architecture.md)

Observed source is the actual 277 frontier rows, 49 families, as of pinned source commit [a033bf6](https://github.com/tjonesy10/ai-techniques/commit/a033bf6c7fff84b2abf6b5efb0f5c5698228bb62). Source file and manifest included. This checks correct use of the lab's ledger as observed evidence, not whether every paper/measurement is scientifically true. 810 fixed typed tasks (277 source summaries, 277 current frontier queries, 128 comparable +128 incompatible pairs). Five snapshots: first partial arrival, two actual-row arrival waves, simulated 12 cost changes +8 withdrawals +5 conflicting scopes, then original restoration. No actual ledger edits or external publication from the simulation.

| Policy | Correct /4050 | Stale releases | Exact evaluations | Comparison work |
|---|---:|---:|---:|---:|
| Numeric-only | 3,493 | 0 | 4,050 | 10,752 |
| Exact recompute | 4,050 | 0 | 4,050 | 10,752 |
| Point-only SQLite cache | 3,741 | 843 | 1,480 | 2,489 |
| Dependency-aware SQLite cache | **4,050** | **0** | **2,116** | **8,251** |

Dependency-aware cache reduces exact evaluations 47.75% and counted comparison work 23.26%. Point-only cache's 843 stale releases include answers that happen to remain numerically correct; 309 answers actually wrong. Numeric-only baseline produces 557 incorrect results by comparing unlike scopes or reporting inconsistent families. Across 3,240 prior receipts checked after changes, 1,934 unaffected receipts remain publishable and 1,306 stale receipts correctly hold. The persistent SQLite cache is closed/reopened between waves; source revision stream is replayed in memory rather than itself stored durably. No actual crash or concurrent external effects in this test.

**Cost tradeoff:** first full recompute .175s vs dependency cache .196s; repeat .157 vs .168s, so cache is slower here despite fewer evaluations. Persistent dependency cache 573,440 bytes vs point cache 557,056 bytes. Whole process peak 35,148 KiB. Cheap comparisons are faster to recompute on this tiny corpus; caching may be worthwhile with expensive acquisition or verification. Do not claim efficiency on time merely from evaluation counts.

Independent scorer independently reconstructs real source snapshot/selection, oracle pair comparisons and family dominance, all 16,200 policy outcomes and 3,240 old-receipt checks; six corruptions rejected. Two canonical result artifacts byte-identical. The full lossless receipt JSON is published as XZ (rather than duplicating two large identical gzip archives), with canonical and repeat digests. Source/task/answer provenance included; no personal data or model calls. All registered gates passed.

**Next:** turn this typed contract into reusable claim checking plus edit/review work queues on real run metadata; separately test natural-language interpretation and typed source evidence. Until then, do not claim general critical thinking, memory or autonomous research. Exact cache is an optimization only if the workload's actual resource/correctness measurements justify it.

Reproduce:
```sh
python tools/x161_run.py SOURCE.jsonl PLAN.json /tmp/x161-a.json.gz /tmp/x161a-fresh
python tools/x161_run.py SOURCE.jsonl PLAN.json /tmp/x161-b.json.gz /tmp/x161b-fresh
python tools/x161_audit.py runs/X161-dev-001 /tmp/x161-a.json.gz /tmp/x161-b.json.gz /tmp/x161-audit.json
# compare sha256 of decompressed JSON to receipt-digests.json
```
