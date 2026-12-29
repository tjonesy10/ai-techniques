# X473 — stable saturated snap restores strict finite-state attention

**Numerical repair confirmed; no economic adoption.** X471's subtraction of two rounded nonzero ReLU outputs occasionally yielded 0.9999998807907104 instead of exactly 1. Replacing it by an equivalent saturating clip gives exact endpoints, with no change to attention, signed readback, or original negative records.

[Frozen protocol](../../docs/wsp-stable-snap-protocol.md). The 648 original rows independently matched their original graph/query identity, including all 200 strict-state failures now exact. Fresh test used 24 disjoint seeded graphs (16,128,768,1536 nodes), one/eight/all queries, frozen/hybrid/refresh modes, both FP32 score schedules, FP16 tiled, and small FP32 one-hot controls.

| Cohort | Exact / total | Query panels | Bank panels | Terminal IDs |
|---|---:|---:|---:|---:|
| Retrospective regression | 648/648 | 10,368 | 1,944 | 62,424 |
| Fresh | 756/756 | 12,096 | 2,268 | 137,052 |

Both fresh precisions preserved strict ±1; minimum fresh signed pre-snap magnitude 0.999997377, one-hot margin 0.999999762. All 216 fresh full/tile pairs matched every panel. Independent integer exponentiation checked every query and complete-bank digest, rejected three corruptions per cohort; aliased keys rejected and bypass yielded ambiguous nonbinary state. Endpoint control recovered exact FP32 where original subtraction did not, and exact FP16. Repeated full fresh receipt bytes matched exactly. No lookup in neural forward; only strict readback and independent baseline use integer IDs.

| Fresh all-query refresh | Logical bank bytes | Max live single score array bytes | Aggregate candidate CPU (six graphs) |
|---|---:|---:|---:|
| n128 FP32 one-hot tile | 131,072 | 16,384 | 0.03170 s |
| n128 FP32 signed tile | 7,168 | 16,384 | 0.00853 s |
| n1536 FP32 signed full | 135,168 | 9,437,184 | 0.43684 s |
| n1536 FP32 signed tile | 135,168 | 196,608 | 0.32468 s |
| n1536 FP16 signed tile | 67,584 | 98,304 | 16.42773 s |

n128 bank reduction 94.53125%; n1536 tiled score array 48x smaller than full. Neither logical byte count nor one score array is whole-process memory. FP16 is slower in this CPU implementation. All exact baseline aggregate CPU timings quantized to zero despite the nanosecond API; several candidate strata also zero. Do not count the meaningless inequality 0<=0 as a speed win. **Every signed stratum lost to the faster of matched sequential and binary-lifting exact code on measured wall time; best ratio 13.48x slower.** Next batch exact baseline invocations above timer resolution and consider a native low-bit/packed implementation only if a whole-workload benefit is plausible.

Retrospective CPU 6.478 s; fresh 245.091 s; independent audit 2.800 s; repeat 240.949 s. Measured fresh/repeat both slightly exceed preregistered 240 CPU-second limit (5.091 and 0.949 s respectively) even though each shell child was launched with `ulimit -t 240` and completed zero; do not treat the budget as met. No further repetition. Peak process RSS fresh 42,292 KiB; repeat 42,124 KiB. Five of six functional/economic gates supported (1–5; gate 6 not established); budget deviation separately disqualifies adoption. Keep the repair as a tested numerical component, not a speed or general reasoning claim. No power measurements.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python tools/x473_stable_snap.py /tmp/x473-old --retrospective)
(ulimit -t 240; python tools/x473_stable_snap.py /tmp/x473-fresh)
(ulimit -t 240; python tools/audit_x473_stable_snap.py /tmp/x473-old /tmp/x473-fresh)
(ulimit -t 240; python tools/x473_stable_snap.py /tmp/x473-repeat)
cmp /tmp/x473-fresh/receipts.json.gz /tmp/x473-repeat/receipts.json.gz
python -m unittest discover -s tests -p 'test_wsp*.py'
```

[Regression score](retrospective/score.json) · [Fresh score](fresh/score.json) · [Independent audit](audit.json) · [Repeat score](repeat-score.json). Next: semantic grounding and clarification on fresh externally authored logic, in light of X472; not increasing depth alone.
