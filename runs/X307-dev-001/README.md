# X307: actual selective execution reproduces X306 — pass

[Protocol](../../docs/api-bank-actual-fallback-protocol.md) · [Prior cost replay](../X306-heldout-001/README.md). Run the deterministic anchored rule first on all 24 prior cases and execute the pinned Dory backend **only** on the 19 cases it holds. Exactly 38 enhanced prompt forwards, 10 skipped versus all 48. The actual selective batch reproduces all 24 previous outcomes: **19 correct annotation releases, zero observed wrong swaps, five held**. All six preregistered gates pass.

| Boundary | Actual X307 |
|---|---:|
| Model process wall s | 123.29 |
| Model process CPU s (including load) | 706.50 |
| Source/fixture setup CPU s | .08608 |
| Deterministic anchor CPU s | .00112 |
| Total of measured CPU components s | 706.59 |
| CPU s per correct release | 37.19 |
| Model tokens | 11,632 |
| Model process peak RSS KiB | 3,331,700 |

For comparison, previous enhanced-only scoring consumed 1,024.77 CPU s for 16 correct (64.05 CPU s/correct), and fallback scoring replay estimated 852.36 CPU s. Actual process+setup+anchor here is below both, but CPU timing varies across executions; do not attribute the entire measured difference to skipping. The direct, robust saving is 10/48 fewer actual forwards on this exact fixture. Prior model restoration (X304), runner compilation/checksum, and final scoring/independent audit not included, so these are not total lifecycle cost or wall power. No inference of watts.

Independent audit verifies 38 selected forwards against manifest and 24 final decisions; separate altered decision rejected. This is a repeat of known matched outcomes, not independent generalization or actual API safety. Candidate calls are privileged options, swaps can be semantically plausible, zero observed error is only a bounded result. Next matched Inkling on unchanged X306 prompts, then genuinely disjoint realistic candidate-generation and admission tests; no tuning on X306/X307.

[Report](report.json) · [Audit](audit.json) · [Decisions](decisions.jsonl) · [Readouts](dory1.tsv)
