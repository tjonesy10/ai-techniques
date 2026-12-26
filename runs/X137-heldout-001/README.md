# X137: typed argument grounding

## Result

On 96 fresh BFCL v3 live_multiple cases, with the correct tool and annotated scalar arguments supplied, none of the methods met the preregistered improvement and coverage targets. This is a favorable oracle diagnostic, **not** a whole-tool benchmark.

| Method | Correct slots | Wrong slots | Held slots | Correct complete | Wrong complete | Incomplete |
|---|---:|---:|---:|---:|---:|---:|
| Literal | 65 | 27 | 149 | 7 | 14 | 75 |
| DistilBERT reader | 77 | 142 | 22 | 13 | 68 | 15 |
| Literal-constrained reader | 73 | 18 | 150 | 12 | 9 | 75 |
| Agreement | 39 | 2 | 200 | 3 | 0 | 93 |

Strict literal recoverability: 149/241 annotated slots; 42/96 complete calls. Literal presence does not identify the role. The reader's improvement over literal is 6.25 percentage points, below the registered 10-point target. Agreement's three correct complete calls pass the precision gate but not the 50% coverage gate; this extremely small sample is not a reliability claim. Neither model nor agreement authorizes any action. Unknown or ambiguous arguments should be clarified or held; generative specialists may recover values not directly present, but must still be evaluated against exact typed outcomes.

## Reproduction

Use the pinned X136 BFCL assets/receipt, X118 model snapshot and the local X137 [asset manifest](model-assets.json). No source requests or gold argument values are republished. See [protocol](../../docs/typed-argument-grounding-protocol.md) and [preregistration](preregistration.json).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
args=(/tmp/x136-assets /tmp/x136-out/receipt.json runs/X136-heldout-001/summary.json /tmp/x118-model runs/X137-heldout-001/model-assets.json)
python -m tools.x137_run "${args[@]}" /tmp/x137-out
python -m tools.x137_audit "${args[@]}" /tmp/x137-out
python -m tools.x137_run "${args[@]}" /tmp/x137-repeat
cmp /tmp/x137-out/receipt.json /tmp/x137-repeat/receipt.json
```

The separately authored audit reconstructed source membership, offsets, types and metrics; all six corruptions rejected. The repeat matched exactly; audit does not independently rerun model logits. Candidate 13.331s wall, 11.243s model forward, 705744 KiB peak RSS; repeat 12.762s, audit 0.731s. See [summary](summary.json). No tool execution, paid inference, power measurements, or real permission checks. Public data may overlap model pretraining; nested calls and missing-slot detection were excluded.
