# X503 source-only admission

197 pinned Parquet shards, one per distinct ProgramBench project. Manifest and all file hashes checked, only id/env/objective/split/task projected. 139,589 source rows, 207 exact environments, one hash-selected environment per family; exact normalized objective duplicates removed and 27 held-out rows overlapping development objectives held. 48 fit, 16 tuning, 132 eligible held-out families (one had fewer than eight tests). Gate passed. No gold/teacher labels read or source code executed.

[Selection](shards.json) and [summary with full audit digest](source-audit-summary.json). Source group selection is reproducible; full audit includes only row IDs and digests, not source code. Run:
```sh
python tools/x503_program_preflight.py /tmp/swe-manifest.json /tmp/x503-source /tmp/x503-audit --fetch
```
The manifest is the pinned [manifest.json](https://huggingface.co/datasets/uchicagobooth/SWE-Decision/resolve/f747432d4bb1c5ccc435a19cd7e812556347728c/manifest.json).
