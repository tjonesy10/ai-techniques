# X49: parallel MDLM proposal + exact constraint filter

Registered at e2b35c789cbf0c537df6c09256ea0b4ba427eeb4; 16 actual MDLM forwards on CPU, 16 fixed four-digit linear-constraint tasks: four unique, four sparse ambiguous, four dense ambiguous, four unsatisfiable. Model raw digit proposals are all invalid (0/16). Exact checked proposal rejects 16/16, thus finds no witness; verification is not completion. Exact lexical scan and model top-two then exact lexical fallback both find witnesses on all 12 solvable cases and correctly exhaust all four unsatisfiable cases. Separate cardinality oracle proves 4 unique, 8 ambiguous, 4 no solution; a model-proposed valid witness would not certify uniqueness.

| Group | Exact lexical checks | Hybrid checks | Lexical elapsed | Hybrid model+ranking+scan elapsed |
|---|---:|---:|---:|---:|
| Unique | 20806 | 20862 | .0173s | .3791s |
| Sparse ambiguous | 15457 | 15497 | .0122s | .3367s |
| Dense ambiguous | 1930 | 851 | .00155s | .2769s |
| Unsatisfiable | 40000 | 40000 | .0323s | .3321s |
| Overall | 78193 | 77210 | .0635s | 1.3248s |

Hybrid used 1.26% fewer checks overall (55.9% fewer in dense subgroup), but 20.9x more total elapsed including 1.2565s of model decision time. Per found witness .00529s lexical vs .1104s hybrid, including failed/unsat attempts; one model load 1.821s excluded from hybrid (accounting for it worsens the tradeoff). Full cardinality scan separately .1276s. For this explicit small linear domain use deterministic solver, not a proposer. A more efficient algebraic or constraint solver may outperform even our lexical reference; no comparison to such solver. Model could be investigated for translating ambiguous input into checked constraints, where the exact baseline cannot simply read provided typed equations.

Independent oracle enumerates 160,000 assignments, reconstructs candidate ordering and checks witness/check count/cardinality for all 16 receipts, rejects five deliberate corruptions. No independent re-execution of model logits. Synthetic explicit constraints, no real systems, benchmark generalization, power or dollar conclusions. See [registered protocol](../../docs/mdlm-constraint-proving-ground.md).
