# X319: Exact state replay on public BFCL mock file tasks

[Preregistered protocol](../../docs/bfcl-filesystem-world-model-protocol.md). Two distinct data structures (original pinned in-memory tree; independently written flat path map) matched output and full structural state including cwd after **223** oracle calls, across all 50 eligible dialogues. 25 prefixes stopped at unsupported operations; the other 25 completed the source trace. 127 mutation/navigation calls and 96 read calls were compared. Errors are included if the returned error matches the reference.

| Later-turn read policy | Exact tool results | Redundant prefix transitions |
|---|---:|---:|
| Cold initial state | 18/63 | 0 (initial state only) |
| Rebuild from complete oracle prefix | 63/63 | 221 |
| Retain verified explicit state | 63/63 | 0 |

All six gates passed. Retained state avoids repeated prefix computation, but still incurs the first execution and storage. The measured CPU boundary for later reads was 0.000362s (retained) versus 0.001408s (rebuild incl. loading mock state); durations are tiny and not robust whole-system speed claims. Full replay command shell timing: real	0m0.172s; user	0m0.106s; sys	0m0.065s. Initial missing /usr/bin/time caused a shell-level zero-execution attempt, then the unchanged command ran with bash timing.

Independent transition semantics were cross-checked at every step. Replaying all hashed receipts again matched; an intentionally altered state digest was rejected. Selection excludes directory-copy/move alias semantics and later non-filesystem calls. No model proposals, no user-intent assessment, no actual external tool execution. This is evidence for cheap durable mock world-state representation, **not** an official BFCL score, autonomous long-term agent capability, or perfect memory.

[Report](report.json) · [Hashed receipts](rows.jsonl) · [Audit](audit.json)
