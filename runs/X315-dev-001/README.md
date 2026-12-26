# X315 first attempt: execution interrupted

[Protocol](../../docs/bfcl-inkling-source-generation-protocol.md). The attached cloud execution session disappeared during the first actual Inkling run. On reattachment no process remained, no complete process receipt existed, and only 17 of 24 output rows were present. Frozen source manifest was unchanged. No correctness or policy adoption scoring was attempted. Partial case CPU 1457.44s and wall 264.14s exclude missing work/setup; peak RSS and total process cost unknown.

Keep this abort, not a completed comparison. Retry all 24 prompts with the identical frozen protocol, not a selective restart based on observed outputs. Partial raw generated values remain outside the repository.

[Abort report](abort-report.json) · [Hashed partial receipts](partial-receipts.jsonl)
