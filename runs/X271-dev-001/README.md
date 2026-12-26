# X271: shared Dory and Inkling text probe

[Preregistered protocol](../../docs/shared-small-model-lab.md) and [frozen task fixture](../../benchmarks/x271/tasks.json). Three CPU processes completed 24 prompts each (72 actual next-token evaluations). Restricted A–D and unconstrained greedy selection share each forward; they agreed on all 72, no invalid labels or missing cases. 144 scored decisions, not 144 separate inferences.

| Backend | Prompt | Exact / 12 (both decoding rules) | Prompt tokens | Case CPU seconds | CPU seconds per correct |
|---|---|---:|---:|---:|---:|
| Dory Q4_K_M 1 loop | direct | 7 | 411 | 45.58 | 6.51 |
| Dory Q4_K_M 1 loop | example | 5 | 895 | 71.07 | 14.21 |
| Dory Q4_K_M 4 loops | direct | 6 | 411 | 113.68 | 18.95 |
| Dory Q4_K_M 4 loops | example | 7 | 895 | 176.26 | 25.18 |
| Inkling IQ1_S 3 loops | direct | 9 | 393 | 150.87 | 16.76 |
| Inkling IQ1_S 3 loops | example | 8 | 865 | 273.10 | 34.14 |

Each context is reset. Prompt tokens differ by model tokenizer; example treatment includes extra prompt work. The model is loaded once per backend and shared across arms: per-arm case CPU includes context creation and forward/selection but excludes shared loading and context cleanup, which are included in full process receipt below. Ratios are case-boundary proxies, not whole-system cost. All configurations measured on same Xeon CPU, six threads, 512 context, unchanged frozen checkpoint; weights hashed before each run (potentially warm cache).

| Backend | Full process CPU s | Full process wall s | Peak RSS KiB | Loaded logical layers |
|---|---:|---:|---:|---:|
| Dory1 | 118.78 | 22.70 | 3279436 | 52 |
| Dory4 | 292.47 | 52.87 | 3293400 | 124 |
| Inkling3 | 426.54 | 76.61 | 7881356 | 48 |

All example adoption gates failed. Dory1 gained s3 but lost a1/a2/a3; Dory4 gained a1/l4 but lost a2; Inkling lost a3 and gained none. Both Dory4-vs-Dory1 depth gates failed: direct −1 correct, example +2 but loses s3 and CPU/correct increases. All three constrained-selection gates failed to improve any answer, though all retained prior correct answers. No tuning or retries. No external tools, model training, inference service, financial spend, or measured energy.

Independent answer key: a1=41, a2=8, a3=47, a4=25; s1=17, s2=B, s3=6.5, s4=cancelled; l1=no, l2=C, l3=no (Q does not imply P), l4=M. The frozen audit accepts an exactly decoded A–D token (optional whitespace) and checks completeness, duplicates and nonnegative recorded timings. Its five pre-specified raw parsing controls cover valid label and malformed, non-UTF8 and blank answers. All 72 raw selections independently checked against the key, plus 72 restricted selections. This is a manually constructed small development set, not evidence that examples, constraint or recurrence broadly fail. Quantization, model capability, raw prompt format, and single-token scoring confound cross-model ranking. Dory1 uses much less case CPU per correct on this diagnostic; Inkling direct gets more correct. Neither comparison establishes equal-quality superiority.

## Reproduction and next work
Exact commands in [protocol](../../docs/shared-small-model-lab.md), checkpoint/revision/hash in runner. Raw prompt, per-task receipts, process receipts, compact runtime metadata, audit and registration are in this run directory. No separate model repos required. Next extend this interface to a frozen larger external text dataset; add multi-token reasoning and separately verified tool proposals, retrieval and revision-aware memory, retry/search and uncertainty-based routing. Evaluate every method versus the exact solver or cheap direct baseline with matched outcome criteria, fixed task limits, and process-level compute. Keep weights external to Git. The protocol's phrase "Dory IQ Q4_K_M" is a naming typo; tested Dory is Q4_K_M, as pinned in code; no configuration change.
