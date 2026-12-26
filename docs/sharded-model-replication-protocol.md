# X318: actual restartable inference profile replication

X315's attached execution session stopped after 17/24 outputs. Incomplete work could not be scored. A new [resumable inference tool](resumable-model-probe.md) writes immutable shard-level source and process receipts so future agent interruption wastes, at most, one unfinished shard rather than an entire sample. The design must not silently change a model's answers or conceal repeated startup.

Freeze the exact X310 Dory1 source-only BFCL prompts and source manifest; retain known prior full-batch outputs as the comparator. Development replication, not new capability evidence. Prepare with X310 source-only generator and assert identical manifest; freeze six shards of four prompts in the original order, same pinned Dory2.0-4B checkpoint, one loop, six threads, 1024 tokens and 96 output tokens as the original JSON probe. Invoke one shard per command, exit between shards, verify accepted receipts and run until the final merge. Do not reuse a partially completed attempt. Every failed attempt's known process cost is additional; any interrupted attempt without a receipt means complete lifetime CPU is unknown. No deliberately terminated actual model process is required; unit tests exercise an incomplete attempt and tamper rejection.

Compare source/prompt hashes, token counts, stop reason, raw output digests, strict model proposal digest/validity/correctness and capped mixed candidate order and correctness flags to all 24 archived X310 rows. The scorer and independent typed-field audit are unchanged X310. Verify the sharded merge-ready digest marker and six four-row shard receipts, and check a corrupted copy of the marker is rejected. Actual per-shard process CPU and wall sums, maximum individual peak RSS, and failed attempt costs; compare total known CPU with X310's actual process CPU. Compilation, input preparation and orchestration are outside the existing process measurement boundary. Do not claim whole-system energy. Gate: all24 input identities/token lengths, all24 raw output digests/counts/stops, all24 typed/candidate decisions identical; all six shards completed; no unknown failed cost and total known CPU at most1.25x full batch. All five gates required. No actual tools, paid compute or power.

```sh
python -m tools.x310_bfcl_model_generate --source /tmp/bfcl --workspace /path/to/models --output /tmp/x318 --backend dory1 --prepare-only
# Invoke exactly once per shard; the seventh invocation merges.
python -m tools.resumable_model_probe --input /tmp/x318/inputs.tsv --state /tmp/x318/shards --workspace /path/to/models --kind json --backend dory1 --size 4 --merge-to /tmp/x318
python -m tools.x310_bfcl_model_score --source /tmp/bfcl --output /tmp/x318 --backend dory1
python -m tools.x310_bfcl_model_audit --source /tmp/bfcl --output /tmp/x318 --backend dory1
python -m tools.x318_sharded_probe_compare --output /tmp/x318
```

Source and generated values remain local; publish only hashed rows, plan digests and process summaries.
