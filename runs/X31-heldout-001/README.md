# X31: external RuleTaker grounding and restricted natural language

Recovered both source dev files at the pinned authors' repository commit under the preregistered ranges (128 rows per block, four blocks per file). Dataset slices are not redistributed; input and output hashes, row indices, label/solver output and witnesses are retained. To reproduce, fetch the paths and ranges in [the protocol](../../docs/external-logic-proving-ground.md) into ordinary-101.jsonl, ordinary-701.jsonl, ordinary-1301.jsonl, ordinary-1901.jsonl and corresponding hard files; use UTF-8 with newline separators and no trailing newline, as returned by the connector. Compare hashes in report.json. The raw input lines are intentionally absent.

| Source/representation | Supported rows | Label matches | Cheap complete pairs | Complete solver sides independently checked |
|---|---:|---:|---:|---:|
| Ordinary supplied DIMACS | 453/512 | 453/453 | 453/453 | 906 |
| Hard supplied DIMACS | 512/512 | Polarity-free 512/512 | 354/512 | 1,024 |
| Hard restricted text compiler | 512/512 | 512/512 | 354/512 | 1,024 |

DPLL and SymPy matched on all 2,954 solved formula sides. All available cheap answers matched the oracle, including 851/1,024 hard sides. Four deliberately invalid certificate controls rejected. Unit propagation plus verified default completion can finish many proof tasks, but must abstain or fall back on the challenge. The complete solver can solve supplied form; a strict, narrow unary single-entity grammar can compile these harder texts. Neither result proves general natural-language reasoning.

Two source-encoding findings:
- All 59 strict ordinary rejections were labeled unknown; the final query introduces a variable larger than the DIMACS header permits while every base-theory variable fits the declared bound. The preregistered strict parser correctly refused these inputs. Repair was not applied. Diagnostics preserve the exact row IDs and bounds.
- Hard DIMACS final unit cannot be interpreted by a single fixed polarity convention: treating it as negated query agrees with labels on 127/512, treating it as positive query on 385/512. The independent named-entity compiler agrees with published text labels and the unordered SAT pair for all 512. Its language interpretation is checked by labels, not a second independent compiler.

Posthoc summation of measured per-formula times (not a measured integrated route): ordinary cheap + fallback 61.8 ms vs unconditional DPLL 85.7 ms; hard source 65.6 vs 57.0 ms; hard text 66.1 vs 56.6 ms. On the challenge, the added gate may cost more than simply using the complete solver. Timing of these very small formulas is noisy, algorithm order fixed. No wall-power measurement.

The source paper reports dramatic natural-language neural model accuracy drops on its challenge; those percentages are not directly comparable to the solver's privileged grounded inputs or the narrow compiler. This is a public, correlated developer sample newly used in the lab, not secret holdout or a full ProofWriter archive. The next test should pre-register a narrowly justified header-extension repair and fresh range audit, and independently verify NL compilation beyond the single-entity subset.

```sh
python3 benchmarks/external_logic/evaluate.py --data /tmp/rt-slices --out /tmp/x31
python3 benchmarks/external_logic/verify.py --data /tmp/rt-slices --run /tmp/x31
python3 -m unittest discover -s tests -q
```
