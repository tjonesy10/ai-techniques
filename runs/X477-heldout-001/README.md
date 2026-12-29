# X477 — one shared recurrent binding bank, nested frames

**All six functional gates passed; no economic adoption.** A programmed cross-attention/gated tensor block selects the current stack address, copies its event and subject, emits typed bindings, and clears/restores frames through shared shift weights. No resolved parent, inherited entity or gold edge enters the input adapter. One capacity-24 bank per precision handles every example, including sibling re-entry. This is the typed execution substrate for a prospective text frontend, not an English parser, learned model or claim of a new general transformer architecture.

[Frozen protocol](../../docs/wsp-binding-stack-protocol.md); [implementation](../../runtime/wsp_binding_stack.py); [independent integer verifier](../../tools/audit_x477_binding_stack.py).

| Maximum nesting | Valid / malformed | Active commands | Inheritance commands | Panels per precision (incl. padding) | FP32 / FP16 exact traces |
|---:|---:|---:|---:|---:|---:|
| 1 | 32 / 32 | 112 | 0 | 288 | 32 / 32 |
| 4 | 32 / 32 | 723 | 143 | 920 | 32 / 32 |
| 12 | 32 / 32 | 2,418 | 546 | 2,648 | 32 / 32 |
| 24 | 32 / 32 | 4,889 | 1,106 | 5,184 | 32 / 32 |

All 128 malformed streams were held by structural admission (not by the neural block). All 128 admitted traces matched each precision and the exact baseline: 9,040 full stack and emission panels per arm, including zero terminal state and at least five extra loops. The verifier recomputes independent integer trace digests from each input, not from the candidate state. All eight weight faults detected: flat attention, no pop, swapped role mapping, and disabled inherited subject in each precision. Repeated receipts byte-identical. This validates behavior within the declared grammar and bounds, not inferring the correct relation from text or a general proof of all streams.

| Resource | FP32 | FP16 |
|---|---:|---:|
| Fixed bank bytes | 7,668 | 3,834 |
| Mutable state bytes per case | 25,700 | 12,850 |

Logical arrays, not peak process memory. Initial main run CPU 8.958 s, peak 29,808 KiB; repeat 9.536 s, same RSS. Combined encoding 0.0094 s, forward 5.0879 s, strict decoding 2.1677 s, structural admission 0.0120 s. Compilation quantized to zero in the first CPU timer and 0.00393 s in repeat, not free compilation. Exact baseline (16 batched complete-trace runs, reported mean) 0.08249 s; both candidate precisions together spend ~88x that CPU in encoding/forward/decoding alone. Mutants 0.21167 s; total includes all exact repetitions; no precision-specific latency claim. Continue using ordinary exact stack code for this task. No power measurement.

Replay (frozen seed; no model downloads):

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 120; python tools/x477_binding_stack.py /tmp/x477 47720261229)
python tools/audit_x477_binding_stack.py /tmp/x477/receipts.json
(ulimit -t 120; python tools/x477_binding_stack.py /tmp/x477-repeat 47720261229)
cmp /tmp/x477/receipts.json /tmp/x477-repeat/receipts.json
python -m unittest discover -s tests -p 'test_wsp*.py'
```

[Score and receipts digest](score.json). Next: ground typed proposals in previously unseen independently annotated controlled language or use actual model-proposed adapters, and hold ambiguous cases. Reuse the typed execution contract for protected state; do not replace faster exact code without a whole-worker benefit. Do not run larger synthetic trees just to improve an already exact result.
