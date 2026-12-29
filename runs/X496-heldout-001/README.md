# X496: durable deployment of a compiled recurrent text specialist

**4/6 frozen gates passed. No economic adoption.** All 256 distinct externally authored BIG-bench Dyck inputs agreed with the independent exact stack under a sufficient capacity. Three *synthetic* policy revisions change the supported capacity (8, 32, 4); each revision replays the same tasks, not three independent cohorts. Explicit task ID is supplied. No model intent routing, new Dory/Inkling forwards, or real authority changes.

Source: [BIG-bench pinned revision](https://github.com/google/BIG-bench/tree/092b196c1f8f14a54bbc62f24759d43bde46dd3b/bigbench/benchmark_tasks), [license](https://github.com/google/BIG-bench/blob/092b196c1f8f14a54bbc62f24759d43bde46dd3b/LICENSE) (Apache-2.0). [Frozen protocol](../../docs/wsp-durable-stack-protocol.md), exact SHA pins and selection procedure. Only hashes/row IDs of original source examples and outputs are stored. Reproduce from repo root by downloading both named task.json files to a directory as dyck_languages.json and word_sorting.json, then `OPENBLAS_NUM_THREADS=1 python3 -m tools.x496_durable /path/to/sources` and `python3 -m tools.audit_x496 /path/to/sources`.

| Synthetic policy | Exact / neural accepted of 256 | Stale capacity-8 unsafe diagnostic | FP32 bank bytes | FP16 bank bytes |
|---|---:|---:|---:|---:|
| 8 slots | 181 | 0 | 1,170 | 588 |
| 32 slots | 256 | 75 supported missed | 13,266 | 6,636 |
| 4 slots | 93 | 88 disallowed outputs | 498 | 252 |

The numerical recurrent block uses shared compiled up/down matrices, position attention, gating and a sticky invalid-state latch. It sees raw bracket tokens only. The stack is dynamic activation state; the artifact is static weights (not a whole Transformer checkpoint). Both FP32 and FP16 matched the exact interpreter at every step, 38,868 decoded state checks across 2,112 rows (including unsupported/invalid controls), with no source label conflicts. All 48 altered artifact bytes rejected; wrong policy, stale promotion, stale token and extra payload controls also rejected. For every accepted output at both precisions, deliberate wrong answer and defective final trace failed comparison (2,120 controls). Independent audit reconstructed 2,112 source/control receipts using a separate string-reduction oracle, rejected 32 altered receipts. Two complete replays in different SQLite databases had identical artifacts/receipts. Registry storage 12,288 bytes per run; verified artifact loaded once per restarted batch; no actual process kill or deployed authorization.

| CPU seconds, all three revisions | Correct accepted |
|---|---:|
| Direct exact | 0.00939 | 530 |
| Cold FP32 | 3.25886 | 530 |
| Reused FP32 | 3.04061 | 530 |
| Reused FP16 | 3.40289 | 530 |

Reuse saved 6.70% vs cold (missed 10% gate); 323.73x direct CPU (missed 2x gate). Timing includes compiler, durable registry and artifact load for cached paths, independent exact verification for both neural paths, but the cached path also produces per-row receipt digests and verifies deliberate outcome corruptions, while cold does not. This asymmetry precludes a precise matched savings claim; the preregistered gate remains failed and no adjustment is made to its outcome. Direct baseline already emits exact full trace. Whole run including repeat 19.272 CPU s; peak process RSS 36,704 KiB. No model inference or power measurements.

The major practical result is that a correctly computed but obsolete skill result can violate a revised contract. An unchanged capacity-8 bank would have incorrectly offered 88 outputs under the stricter local policy; version-bound reuse stops this at artifact selection. This is not semantic authorization for real effects. Ordinary code is substantially cheaper. Reuse the registry discipline for other model-generated artifacts, but not the neural stack for this task.

Next: test externally authored **mixed** tasks that require uncertain natural-language dispatch; use a frozen candidate classifier/model only where direct typed routing cannot answer. Include explicit abstention, separate independent outcome checks, and a version-bound skill cache under changes to actual input contracts. Prioritize the semantic bottleneck; do not optimize classical string-stack recurrence further.
