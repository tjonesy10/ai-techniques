# X153 — actual native low-bit models on external clarification

**Both failed.** Both Bonsai binary and ternary returned ACT on all 24 heldout cases, including the 12 requiring clarification. Neither beat the trivial always-act baseline. This is an unusually clear example of why near-zero ambiguity effect does not establish understanding: both models also have zero completeness effect.

Frozen [protocol](../../docs/muddlebench-native-model-protocol.md), [manifest](manifest.json), and [audit](audit.json). Six complete publisher-test HammerBench quadruples, six distinct source task IDs, length-capped and hash-ranked before model scoring. Full public dialogue, schema and request serialized as fictional data; no cell, oracle, task ID, tool access or external actions. Same 13,032 prompt tokens per model, CPU 4 threads, verified native b13708 llama.cpp and binary/ternary GGUF weights. Constrained A/B generation, no cache reuse.

| Policy | Correct first decisions /24 | Correct acts /12 | Correct asks /12 | Perfect quads /6 |
|---|---:|---:|---:|---:|
| Binary model | 12 | 12 | 0 | 0 |
| Ternary model | 12 | 12 | 0 | 0 |
| Always act | 12 | 12 | 0 | 0 |
| Always ask | 12 | 0 | 12 | 0 |
| X152 target fixed | 14 | 6 | 8 | 1 |
| X152 target calibrated | 13 | 1 | 12 | 0 |
| X152 context fixed | 12 | 4 | 8 | 0 |
| X152 context calibrated | 14 | 2 | 12 | 1 |

Neither model meets ask, accuracy or completeness-effect thresholds. All 48 initial decisions valid grammar, no overlength failures. First eight fixed cases per model repeated in opposite arm order, all exact, 16 repeat receipts; 11 corruption controls rejected. Tiny matched subset, one domain, forced label format, no alternative prompt tuned. ACT doesn't establish the right action or correct arguments; correct first-decision score only.

| Model | File bytes | Initial peak server KiB | Cold 24-prompt time (s) | 8-prompt repeat (s) |
|---|---:|---:|---:|---:|
| Binary | 248,302,272 | 1,152,776 | 238.52 | 64.77 |
| Ternary | 490,163,968 | 1,389,152 | 195.87 | 68.59 |

Binary file 49.3% smaller, observed initial server peak 17.0% smaller, initial wall time 21.8% slower. Repeat subset order changed; binary slightly faster on repeat. Other light lab activity occurred during original CPU runs, so timings are observed shared-environment values, not isolated kernel benchmarks. Prompt/template, tokenization, server startup and shutdown included; no download, external tools, audit or power cost. No reliability or universal quantization recommendation.

Next: separate tool rank and missing-argument localization on the full publisher task split (X154); pass semantic proposals to the [argument-evidence contract](../../docs/argument-evidence-contract.md), not directly to actions.

Reproduce with pinned MuddleBench static files and X147 model assets:
```sh
python -m tools.x153_run SOURCE --manifest
python -m tools.x153_run SOURCE --cache ASSETS --out OUT/binary --arm binary
python -m tools.x153_run SOURCE --cache ASSETS --out OUT/ternary --arm ternary
python -m tools.x153_run SOURCE --cache ASSETS --out OUT/ternary-repeat --arm ternary --repeat
python -m tools.x153_run SOURCE --cache ASSETS --out OUT/binary-repeat --arm binary --repeat
python -m tools.x153_audit SOURCE OUT
```
Use a copy of the pinned manifest in OUT for audit. Server logs are local only.
