# X570: quarantined conformance rows and recurrent source-address workflow

[Frozen protocol](../../docs/pointer-patch-row-quarantine-protocol.md)
extends [X569](../X569-dev-001/README.md) without altering the pinned
source. Obtain the two files from the commit in
[X569's protocol](../../docs/pointer-recurrent-patch-protocol.md).
No source snapshot is redistributed.

All six conformance gates pass. The 112 source rows include 2 entire
duplicate-member quarantines, 2 disabled, 57 unsupported-op, 6 empty,
3 invalid-field and 42 eligible rows. All 29 successes and 13 error
outcomes match the source labels and independent immutable interpreter.
54 attempted operations, including three successful multi-operation
cases and four resolved escaped addresses. All 20 finite transitions
are independently verified in each precision (float32 and float64).
Canonical outcome digest (same for forward/reverse):
`564121d506001c9f9aad09d0caaf6c67d65e619f7f258fa167cc1f5cbdead36c`.

Each resolved operation checks content-addressed pre-document,
exact raw path, decoded token sequence, operation index and target
value digest before editing a local copy. 281 invalid controls held,
including 20 stale observations after state changes, plus different
index after successful unchanged state. Independent audit reconstructs
all receipt and outcome digests; no original documents or addresses
are published. This is a trusted in-process adapter on a bounded patch
subset. It is not a full RFC6902 implementation, arbitrary natural
language, real user authorization or durable transaction/persistence.

| Measured CPU seconds | Forward FP32 | Reverse FP64 |
|---|---:|---:|
| Direct arm | 0.004252 | 0.005951 |
| Recurrent arm including bank build | 0.003222 | 0.002764 |
| Full run (source, arms, controls) | 0.021045 | 0.023683 |

Banks are 720 and 1,440 bytes. Entire run wall 0.021/0.024 s; peak RSS
22,992/22,348 KiB; independent replay audit CPU 0.00686 s. The
preregistered CPU criterion passes numerically, **but no adoption or
speedup claim is justified**: both replays run the direct arm first,
so Python's regex and other cold-start effects are not counterbalanced,
and the timings are a few milliseconds. Independent audit and controls
are separate from main arm timing. Use a fresh workload and alternate
arm order in isolated processes with prewarmed and cold cases, or
retain the simple direct implementation. Do not retune the same cases.

Reproduce (both source files placed under /tmp/x569-assets):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x570_pointer_patch /tmp/x569-assets /tmp/x570-f.json forward
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x570_pointer_patch /tmp/x569-assets /tmp/x570-r.json reverse
python3 -m tools.audit_x570 /tmp/x569-assets /tmp/x570-f.json /tmp/x570-r.json
python3 -m unittest discover -s tests -p test_recurrent_pointer.py
```

Next: test ordered source-addressed multi-stage changes in a durable
worker across interruption and explicit revision; require independent
semantic acceptance, and if recurrence is pursued, a credible fresh
matched CPU benchmark. Keep known deterministic operations out of the
language model unless measured hybrid benefit justifies them.

Verification: 3 targeted tests and 690 full-suite tests (689 passed,
one skipped) with existing pinned optional dependencies; corpus,
resources, preregistrations, generated outputs, links and diff checks.
