# X567: publication-time fencing for compiled specialists

[Preregistered protocol](../../docs/compiled-specialist-publication-protocol.md) ·
[metrics](metrics.json) · [forward](forward.json) · [reverse](reverse.json).

All six conformance gates passed using two X494 fitted heads and the X565
known coordinate transform. This is an actual multi-process local SQLite
fixture, but the authority changes and vectors are synthetic. No model
forward, new semantic labels, learned migration or formal runtime proof.

Per replay: 12 fenced histories versus eight isolated check-before-only
histories, 20 rational-reference scores. The child computed and checked a
proposal before the parent updated the authority in a separate connection.
Four stale histories (two same-coordinate epoch bumps and two changed
coordinate transforms) yielded no accepted row even after repeated attempts.
The check-before-only comparator incorrectly published all four stale
proposals; equal numeric meaning does not preserve scope or current identity.
Both unrelated-scope changes left A eligible. Eight current safe histories
settled exactly one row each. Four actual process exits were recovered:
two before commit (71; no row and first settlement after restart), two
after commit (72; existing receipt and exact replay). All 88 negative
controls per replay held: altered binding including depth, regenerated
proposal identity, score, decision, and conflicting valid alternate input.
Both schedules yielded identical canonical receipts, SHA256
`7a8075e0d08a91c529a3a66a9d7d79767df592138d8e0cef13c4c2d0aeb90d8c`.

Wall 2.850/2.335 s; parent CPU 0.203/0.184 s, child CPU 2.638/2.153 s;
child peak RSS 27,436/27,368 KiB; independent audit CPU 0.759 s.
These include both comparators and process launches; not an economic
comparison between arms. The evaluator checks the original binary
coefficients exactly with rational arithmetic. Serialization checks
reconstruct compiled coefficients separately, using the same NumPy
dot for the intercept receipt. Versions: NumPy 2.3.5, single BLAS thread.

Initial same-protocol conformance replay also passed; [initial metrics](initial-metrics.json) and freeze are retained. The runtime had a comparator bypass flag, so it was removed and the deliberately unsafe comparator moved to the experiment module. A full fresh repeat preserved every canonical receipt and count. No gates or data changed.

Only the trusted adapter constructs Checked; it validates the fitted
head, transform, request vector and score before transaction. SQLite
is the trusted fixture authority. The revision/transform/depth tuple
is reread under BEGIN IMMEDIATE, the other binding fields are pinned
deterministic functions of that tuple and the request. An identifier
digest is not a signature. A checked object is not a general security
capability and Python cannot isolate malicious in-process code. No
external delivery, general permission system, arbitrary scope
inference, concurrent new revision qualification, or semantic or
economy adoption. A historical row remains stored but a stale retry
does not release it as current. Request IDs are immutable per scope;
a newly authorized revision needs a new request ID. Unit tests include a
revision bump after a prior settlement, plus stale CAS.

Next: apply the publication gate to an actual source-authorized text
specialist workflow with independently supported current evidence.
Separate proposal generation from exact semantic authority; abstract
Rust/Lean correspondence for this binding protocol can follow if
the interface survives real workload tests. No power measurements.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m tools.x567_compiled_publication forward /tmp/x567-f.json
python3 -m tools.x567_compiled_publication reverse /tmp/x567-r.json
python3 -m tools.audit_x567 /tmp/x567-f.json /tmp/x567-r.json
python3 -m unittest discover -s tests -p test_compiled_publication.py
```

Verification: both targeted tests passed, full pinned dependency suite
684 tests (683 passed, one skipped). Corpus 4,702 records, 62 pinned
resources, all preregistration, findings/frontier/site, links and diff
checks passed. The deliberate unfenced comparator is not in the runtime
module's public interface.
