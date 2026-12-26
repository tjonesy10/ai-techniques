# Restartable local model inference

A cloud execution session interrupted X315 after 17/24 generations. The missing full process receipt meant the first attempt could not be scored. The full retry used the identical predeclared batch. For future large local experiments, freeze a **sharded execution profile** before inference and use the [restartable probe](../tools/resumable_model_probe.py) rather than trusting a single uninterrupted session.

The tool fixes input bytes, ordered IDs, shard size, checkpoint/runtime pins and harness implementation hashes at initialization. Each invocation handles at most one unfinished shard. Each attempt has a separate directory and existing model harness process receipt. A successful attempt is accepted only after expected ordered row IDs, exact input digest, row shape and process success are verified. An interrupted attempt is never overwritten or silently completed. Re-entry recomputes the entire immutable plan and rechecks accepted output and receipt digests. A local file lock prevents two concurrent writers. Run again until the status is `complete` or `merged`.

```sh
python -m tools.resumable_model_probe \
  --input /tmp/new-frozen-run/inputs.tsv \
  --state /tmp/new-frozen-run/shards \
  --workspace /path/to/models --kind json --backend inkling3 \
  --size 4 --merge-to /tmp/new-frozen-run
```

The script emits scorer-compatible combined model rows and an aggregate process receipt **only** after every shard was accepted. Check `merge-ready.json` and its three digests before scoring; if interrupted during merge, run again to rematerialize. The merged receipt reports successful process CPU/wall sums and maximum shard RSS, known failed-attempt CPU/wall separately, and the number of interrupted attempts without cost receipts. Unknown failed cost does not become zero. Report all attempts, including unknowns, when making economic comparisons. Repeated shard load time is real; aggregate wall is summed process duration, not continuous elapsed campaign time. The older harness timings exclude checkpoint hashing/building and external orchestration, so this is not whole-system energy/cost.

This does not establish that outputs are invariant under process sharding: match results against a separate full-batch replication, including invalid outputs and token identities. The plan and each shard are private working artifacts that may contain raw public dataset text or generated values; publish only allowable hashes, summaries and receipts. Do not retroactively change a completed or frozen single-process experiment to claim a sharded result. Synthetic tests cover incomplete retry, immutable plan, output integrity and combined receipts; actual model sharding remains to be validated.
