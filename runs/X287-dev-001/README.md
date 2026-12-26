# X287: scalable symbolic query projection

Frozen commit `4fdb84d1840466609cbe3a5bcff22021947d3b4d`. [Protocol](../../docs/clarification-query-projection.md).
Independent full enumeration checked 3,093,832 potential assignments, 24 fixtures, 72 exact solver outcomes and five corrupted controls. All exact world counts, projections and action decisions matched.

| Solver | Attempted transitions | CPU s | Wall s | Max stack/frontier records | Max projection entries | Gate |
|---|---:|---:|---:|---:|---:|---|
| dfs | 1,207,626 | 1.120192 | 1.125602 | 11 | 171 | baseline |
| dp | 112,317 | 0.124855 | 0.129743 | 6,069 | 171 | True |
| hidden_first | 66,546 | 0.064273 | 0.064274 | 3,267 | 171 | True |

Family-specific reductions vs DFS (negative means more):

| Family | Original DP transition reduction | Hidden-first reduction | Original CPU speedup | Hidden-first CPU speedup |
|---|---:|---:|---:|---:|
| symmetric | 95.6% | 99.2% | 26.61x | 147.52x |
| sparse | 99.3% | 99.6% | 99.20x | 196.53x |
| dense | 17.2% | 34.7% | 0.99x | 1.59x |
| conflict | 97.4% | 99.7% | 37.14x | 258.01x |

Exact state merging preserves multiplicity of feasible worlds as well as requested quantity and clarification partitions. Peak logical records are not bytes or RSS; dynamic programming may consume more memory than streaming DFS. Measured CPU includes solver setup but not independent verification or process startup. No power, paid compute, or model calls. No claim of general constraint-solution scaling or natural-language understanding.

Next: external dialogue context and paired source-transfer tests X288/X289; preserve exact typed solver as a separable authority.
