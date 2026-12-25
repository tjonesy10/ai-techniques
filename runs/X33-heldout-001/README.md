# X33: source-bound proof and countermodel certificates

Pinned standard and hard RuleTaker dev ranges (64 rows starting 501, 1201, 1501, 2501 per source) were registered before retrieval, distinct from X31/X32. Source input hashes in report.json, complete per-row certificates in the eight JSONL files. The raw source data is not copied here.

| Outcome | Ordinary | Hard | Total |
|---|---:|---:|---:|
| Correct external labels | 256/256 | 256/256 | 512/512 |
| Complete formula sides independently checked | 512 | 512 | 1,024 |
| Satisfying finite assignments | 376 | 256 | 632 |
| Unsatisfiable proofs | 136 | 256 | 392 |
| Cited clause and source-sentence subsets independently UNSAT | 136 | 256 | 392 |
| Source sentences cited / full available, summed per refutation | 1,169 / 1,864 | 1,142 / 4,882 | 2,311 / 6,746 |

All accepted refutation nodes establish exactly what their cited grounded clause supports. For every proof, an independent SymPy SAT solver also verified both full formula and cited-ground-clause subset, then the whole cited-source-sentence subset, are unsatisfiable. The cited sentence list is 65.7% smaller in aggregate than the full corresponding contexts, but it is not asserted minimum. Each false query side has a refutation, each satisfiable side a verified finite model. Unknown requires two models (one for each side), unlike guessing or treating absence as false. The source-bound checker cannot certify arbitrary prose; it shares the controlled compiler.

All 3,864 deliberate certificate mutants rejected: 1,024 stale hashes, 1,024 wrong query sides, 632 flipped query bits, 392 altered citation lists, 392 invalid conflict indices, 392 reversed unit literals, and eight missing branches. These mutations leave the original verdict unchanged, so checking only that verdict would not check evidence validity. Six explicitly off-grammar inputs rejected. All 59 unit tests passed.

Total serialized certificates: 210,675 bytes (both query sides). Checker summed per-certificate wall times 21.7ms vs producer 187.3ms, after grounding and before independent SymPy cross-check. This measures tiny local operations at fixed order, not end-to-end throughput, power or deployment performance. No requirement to beat generic SAT or minimal-proof search. All examples are generated controlled-language, public development data; posthoc comparison finds zero exact earlier theory strings, but 20 hard row IDs previously seen, 24 ordinary unique theory strings and 132 hard strings in this sample. Rows are correlated.

Next: validate semantically equivalent paraphrases, explicit rejection when language is outside the solver's scope, and models proposing grounded interpretations/certificates with a checker that cannot be bypassed by a correct final guess.

```sh
python3 benchmarks/source_certificate/evaluate.py --data /tmp/rt-cert --out /tmp/x33
python3 benchmarks/source_certificate/verify.py --data /tmp/rt-cert --run /tmp/x33
python3 -m unittest discover -s tests -q
```
