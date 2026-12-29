# X465: Relational English binding and sparse recurrent weights

[Protocol](../../docs/wsp-relational-proofwriter-protocol.md) · [Score](score.json) · [Independent audit](audit.json) · [Preregistration](preregistration.json).

External synthetic English ProofWriter, same pinned mirror as X464, distinct relational test families. No raw text redistributed. Both parsers structurally agreed on 207 validation theories; no labels scored. The independently selected cohort covers 120 validation-disjoint test theories and all 2,880 questions. One universal subject variable, six binary relation verbs with constant objects, explicit negation, conjunction and property ellipsis. Arbitrary relational joins, general natural language and learned binding remain untested.

| Method | All 2,880 | QDep >=3 (772) |
|---|---:|---:|
| Explicit facts only | 1,680 | 52 |
| Fixed 1 | 1,920 | 52 |
| Fixed 2 | 2,160 | 52 |
| Fixed 4 | 2,640 | 532 |
| Adaptive dense/sparse float32/16 | 2,880 (100%) | 772 (100%) |
| Direct symbolic closure | 2,880 (100%) | 772 (100%) |

All 120 parse, all 742 adaptive round passes match both numerical encodings and independent symbolic traces, including final stability checks. 240 fact/rule removal interventions match independently, 260 answer changes. Source order determines deletion, and these are logic interventions, not causal identification.

| Implementation | Stored artifact bytes, sum across theories | Compile + inference CPU s, sum |
|---|---:|---:|
| Direct symbolic | not measured | 0.00962 (closure only) |
| Dense float32 | 2,601,596 | 0.02481 |
| Sparse float32 | 47,156 | 0.02226 |
| Dense float16 | 1,300,798 | 0.04034 |
| Sparse float16 | 40,238 | 0.01952 |

Sparse saves 98.19% of dense float32 artifact bytes and 96.91% of float16 bytes, counting int32 gather/write positions and numerical biases, with implicit unit coefficients. These are not peak RSS savings, and the sparse array implementation is not a fused accelerator kernel. Sparse float32 end-to-end compile + closure is 2.31x direct symbolic closure, and only 10.3% faster than dense float32; parsing/grounding common 0.03458 s. Sparse float16 is 51.6% faster than dense float16 in this single CPU run. No neural advantage over ordinary code. 11,092 atoms and 3,459 grounded rules. Primary total 1.1264 CPU s incl 0.7798 dataset read/selection; RSS 182,596 KiB; separate audit 0.8563 CPU s. Two corruption controls rejected, repeat exact compressed bytes. Six frozen gates pass.

**Next:** a true two-variable Datalog binding contract with independent relational join oracle, compare grounded versus factored execution and schema-size scaling. Then test non-template English and learned operation/operand proposals, with invalid bindings held and gold never supplied. Exact code remains preferred for this measured workload.

Reproduce using the same source files as [X464](../X464-heldout-001/README.md):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.x465_wsp_relational /tmp/pw /tmp/x465
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.audit_x465_wsp_relational /tmp/pw /tmp/x465
cmp /tmp/x465/receipts.json.gz runs/X465-heldout-001/receipts.json.gz
python3 -m unittest discover -s tests -p test_wsp_relational.py
```
