# X265: bounded cooperative decision certificates

**Negative: no incremental decisions, despite independently reproduced search.** On 48 previously unscored VA contexts (384 presentations), retaining generated goal witnesses and using a cap frontier bound did not improve the exact-goal X263 baseline. This was a text-only deterministic simulation, not a model inference or power experiment.

| Measure | X263 | Bounded certificate |
|---|---:|---:|
| Answered | 272 | 272 |
| Binary source-label correct | 268 | 268 |
| Conditional source-label accuracy | 98.53% | 98.53% |
| All-eight correct contexts | 33 | 33 |
| Source-label false meta | 4 | 4 |
| Expanded states | 64,117 | 64,117 |
| CPU seconds | 15.371 | 16.420 |
| Peak RSS (KiB) | 103,936 | 103,936 |

All 34 generated goal witnesses replayed, all 1,152 program timings and all 48 search receipts matched the separate physical simulator, and candidate repeat was byte-identical. The audit used 27.537 CPU seconds and 123,884 KiB peak RSS. The new logic made no releases: each of 14 capped searches had no generated witness; six had finite concrete minima beyond the frontier bound, eight had no finite candidate. Overhead was 6.8% CPU in this single run. No quality, pair or zero-false-meta gate passed; other comparison and verification gates passed.

## Post-run diagnostics (development observations, not new test results)

All eight zero-initial-bound caps parsed a goal such as “the oven has started baking the potato slices” as a product named potato slices at the oven, even though the stated recipe produces baked potato slices there. This is a concrete semantic parser mismatch; the two physical engines share the parser. It explains why neither could reach that typed goal. Repair the input-vs-output reference via the appliance's exact recipe and validate on a new frozen split. Do not rewrite historical X260–X265 scores.

One source-label disagreement covered all four retained rotations of context `41aee39fb091cedacfb5d1223e3ab5df3d8f69588efb7f9f98ecdbfea60274aa`. The free witness takes four joint steps: chef waits during the first three while assistant turns left, retrieves chickpeas, turns right; chef starts the preloaded pot and assistant places chickpeas on the upper shared counter on step four. Both engines independently accepted it. The presented retained candidates were slower or deadlocked. The source labels are used as supplied, so these are counted as wrong; the witness suggests a source-label or model-semantics discrepancy requiring separate adjudication, not proof that labels are wrong. No inferred exact retained-choice correctness.

## Reproduction

Frozen implementation and [protocol](../../docs/tandembench-va-bound-protocol.md): `570c4e729325a73f20919f0ed188754a6acf0801`. Use the pinned X264 input and label files, with SHA-256 recorded there. Run:

```sh
python -m tools.x265_tandem_bounds baseline inputs.jsonl baseline.json
python -m tools.x265_tandem_bounds bounded inputs.jsonl candidate.json
python -m tools.x265_tandem_bounds audit inputs.jsonl answers.jsonl baseline.json candidate.json
python -m tools.x265_tandem_bounds bounded inputs.jsonl repeat.json
cmp candidate.json repeat.json
python -m unittest tests.test_x265_tandem_bounds
```

Candidate and baseline separate processes, source answers only read by audit. Eight synthetic decision controls cover equality, shorter witness, non-equality, contradictory bound, ties, incomplete candidate and no concrete reachability. Shared goal parser, heuristic, action inventory and scheduler limit independence. No general heuristic admissibility claim. Next: repair exact source goal semantics, test frozen separately; then require stronger generalization on larger fresh slices.
