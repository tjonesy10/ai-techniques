# X569: recurrent source-address compiler in a real compositional text workflow

Use public JSON Patch conformance cases, not generated identifier lookup.
Freeze before retrieving file contents. Source Git commit
`2a928f9044aad35c74e2788d498bcf2c6b91adea`
from [json-patch-tests](https://github.com/json-patch/json-patch-tests).
Git tree metadata (independent of raw file bytes):

| Path | Git blob | Bytes |
|---|---|---:|
| tests.json | ae1f7f02b66f3f924b21efcd3ce42b28296a024e | 18707 |
| spec_tests.json | c160535b340f7c21388a463616ef0bfb4db5f9ca | 4031 |

Download raw bytes only and verify Git blob identity, SHA256 and size.
Use all non-disabled rows having doc, patch (list), either expected or
error, and only test/replace/remove operations with path string, and
value present for test/replace; exclude root remove and empty patch.
Record full source inventory/exclusions, including any unsupported ops.
Not a general JSON Patch implementation or heldout ML benchmark.
Use exact source labels (error presence means failure); if source rows
have ambiguous duplicate JSON member names, reject source before scoring.
Do not remove inconvenient eligible rows after scoring.

One shared linear recurrent finite-state transducer, four state
coordinates and five emission coordinates; five character classes
slash, tilde, zero, one, other. Fixed one-hot float32/64 matrices
compute next state and emission by matrix product; output renderer
appends literal input, emits slash/tilde, starts new token or does
nothing. Root empty string valid, nonroot requires slash, only ~0/~1
valid, escaped slash never separates tokens. No parser or lookup of
transition indices inside the numeric step. Compare direct split plus
strict escape replacement. Independently reconstruct per-state/class
mapping and reference decoder using character scanner in audit. Verify
all twenty transitions, source path results and whole patch output
against separately implemented independent reference patch interpreter
and publisher labels. Preserve order and document states; exact JSON
equality distinguishes booleans from numbers, including nested values,
array indices require ASCII decimal without leading zero, except 0.
Missing target/root remove invalid. No mutation of original doc.
For successful path resolution, emit pre-document SHA, exact tokens,
target SHA and operation index; checked typed path may lead to next
document revision only after independently decoded tokens, source doc
identity and target value match. Per-step invalid controls swap document
digest, operation index, raw path, target digest, tokens; recompute
self-digest. Also compare old checked observation after every
state-changing operation with current doc identity. Identical snapshot
operations may reuse observations only with explicit operation index,
not value equality. This is local immutable computation, not user
authority or external effect.

Run forward float32 and reversed case order float64, both with same
direct comparator, independent all-label audit, canonical outcome
digest must match (precision excluded). Track wall, CPU (build+pointer
parse+execution excluding independent audit, plus audit separately),
peak RSS, tensor bytes and verified steps. No deployment unless
matched recurrent total CPU <= direct both runs. No retraining, paid
compute, power measurement, external effect or real security claim.
Six conformance gates: (1) both pins and complete inventory, nonzero
eligible rows; (2) twenty transition checks at both precisions, and
every direct/recurrent/reference pointer and operation outcome exact;
(3) every eligible source outcome agrees (including expected errors),
with at least one successful multistep case and one escaped address;
(4) every invalid control held, including stale observations after
state changes; (5) reverse replay digest equality; (6) each wall <=180s.
If no multistep/escaped cases or source labeling disagreements, report
gate failure unchanged. No inference about language understanding.
