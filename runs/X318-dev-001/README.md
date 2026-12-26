# X318: restartable actual Dory inference

[Protocol](../../docs/sharded-model-replication-protocol.md). Six independent four-prompt processes over the exact frozen X310 source manifest, one command per shard. All successful shards have digest-checked input/output and process receipts, with an immutable plan and merged marker.

| Comparison with full-batch X310 | Identical /24 |
|---|---:|
| generated_tokens | 24 |
| input_tokens | 24 |
| mixed_digests | 24 |
| mixed_flags | 24 |
| model_correct | 24 |
| model_digest | 24 |
| prompt_sha256 | 24 |
| query_digest | 24 |
| raw_sha256 | 24 |
| schema_digest | 24 |
| stop | 24 |
| valid | 24 |

All five gates passed. Known total sharded CPU 608.25s vs original 658.36s (0.924x). Successful process wall sum 110.50s, peak individual RSS 3,301,212 KiB; 6 attempts, 0 failed attempts with unknown cost. Known costs do not establish complete lifetime CPU if unknown cost exists. This is a matched development replication, not fresh model capability.

Original scorer and alternate field checker verified 24 rows and 699 fields; six accepted shard digests rechecked and a copied merge marker with wrong hash rejected. Process sums exclude compile/checkpoint hashing and orchestration; no actual tools, paid compute or energy measurements.

[Comparison report](comparison-report.json) · [Shard receipts](shard-receipts.json) · [Comparison hashes](comparison-rows.jsonl)
