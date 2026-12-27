# X366: Frozen format-transfer attempt, negative result

[Protocol](../../docs/livecodebench-format-transfer-protocol.md) · [Source hashes](source-manifest.json) · [Report](report.json) · [Audit](audit.json)

479 LiveCodeBench execution-v2 rows, 92 questions and 45 contests. Raw X359 interpreter emits 0/479. Strict adapter emits 0/479, accuracy undefined, not 100%. The adapter's frozen assumption was that the `input` field contains keyword arguments, to be wrapped in f(...). In fact the original field already contains a full function call, as post-score structural inspection of AST (not source output) shows for all 479 rows. 348 candidates passed earlier checks but rejected because the wrapped call looked like one positional argument; 119 exceeded the source AST cap; 12 rejected import restrictions. No output emitted, no source reference agreement measured, no model run under the preregistered stop rule. The representation gate passes vacuously; zero bindings independently checked. Failed coverage and agreement gates retained.

Actual process CPU 1.015s, independent replay CPU 0.660s. 479 hashed receipts independently replayed, intentionally corrupted digest rejected. Gates: {'agreement': False, 'coverage': False, 'representation': True, 'vs_raw': True, 'audit_and_corruption': True}. No source text or raw outputs redistributed, no code executed, no power or paid compute. Reassemble 5 arrays sorted by filename; sorted-key indented JSON with newline as original receipt.

A separately preregistered follow-up may parse the full, exact declared callee rather than wrapping the source call; this experiment does not retroactively change its adapter or results. Source dataset license leaves CC variant unspecified.
