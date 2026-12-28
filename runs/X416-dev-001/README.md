# X416: paired Thinkingless adapter experiment (CPU)

[Preregistered protocol](../../docs/inkling-thinkingless-paired-protocol.md); frozen and published before run at commit 3a22ac5e6ed5d884ba254412951aefd2fff42da4. Four new synthetic tasks, three matched seeds, unchanged base vs norm-matched orthogonal control and directional edit, two interfaces. All 72 rows completed in the one bounded attempt; independent scorer audited raw generated output with a separate key and five controls.

| Arm | Native correct /12 | Native no-final | Forced final-role correct /12 | All 3 prefilled samples correct /4 | Prefill CPU sec/correct |
|---|---:|---:|---:|---:|---:|
| Base | 0 | 12 | 9 | 2 | 29.76 |
| Control | 0 | 12 | 10 | 2 | 26.92 |
| Thinkingless | 0 | 12 | 11 | 3 | 24.21 |

**3/6 gates; not adopted.** In native generation every arm used all 288 tokens (12×24) without a final answer; CPU per correct undefined. Target prefill 11/12 vs base 9/12 and control 10/12 is exploratory, not the primary endpoint and not statistically independent across seeds. Cannot claim Thinkingless reduces native reasoning or improves ordinary tasks. The native 24-token cap is deliberately short; next experiment must pin a larger cap, independently sourced questions and paired matched seeds. Both adapters successfully loaded against this checkpoint (ten tensors each, 0.10 MiB each); not a test of merged weights or BF16 equivalence.

## Environment and complete accounting

- Base: pinned community IQ1_S (7,764,293,056 bytes; SHA256 17a7ff34acb0e1fe878309962458e0633172c7f93ffe3b1c4f5f6b317dc317db), three loop passes, pinned llama.cpp 9835ebd03ce75497e8c6ab04397d1ef4a5c47ebe. Six CPU threads, 512 context. [Adapter checksums and provenance](../../docs/inkling-thinkingless.md).
- One inference process: 370.60 wall seconds, 2184.95 CPU seconds, peak RSS 7,881,428 KiB (7.52 GiB). Per-case CPU totals only account for execution timing measured inside probe; overall CPU includes process/setup overhead as measured by wrapper. Load log and whole-process receipt retained. No measured per-arm peak RAM; no energy/power measurements or paid infrastructure.
- Cold setup separately: verified model download 429.105 wall seconds; pinned runtime setup 72.190 seconds; prerequisite tool installation and compilation outside those and inference boundaries. Setup not amortized into per-arm figures.
- To reproduce using local copies verified by SHA: `python -m tools.x416_thinkingless_probe --workspace /path/to/models --adapters /path/to/adapters --output /tmp/x416`. Restore runtime with `python -m tools.rehydrate_cpu_models --workspace /path/to/models --backend inkling`; see [adapter source](../../docs/inkling-thinkingless.md). Audit archived outputs with `python -m tools.x416_thinkingless_audit runs/X416-dev-001`. The independent check does not rerun inference.
