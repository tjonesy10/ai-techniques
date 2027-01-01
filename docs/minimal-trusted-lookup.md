# X654 — minimal trusted read-only contract

For immutable public reference lookups, separate the trusted manifest and
pure read projection from the durable action workflow. The manifest is
the historical X568/X652 artifact, not a publisher signature. The caller
may select a supported version and exact identifier, but never supply a
digest. A trusted snapshot read grant is a boolean fixture input, not a
caller authorization mechanism. A snapshot query does not promise a
revocable live read or durable publication.

Freeze all three X653 releases and the first two lexical IDs per release.
Compare a pure lookup with an X653 adapter that derives its pin from the
same immutable manifest (no pin in its wrapper signature). Check six
groups with intact bytes, changed selected row, changed unrelated row,
reformatted bytes, unknown version, unknown identifier and denied read.
The direct arm must give six correct projections and hold 36 invalid
cases; cross-check the intact results using SQLite json_each. Reject a
caller-supplied pin at the wrapper boundary and verify that a changed
source and revoked read each block a durable replay. Preserve existing
X653 adversarial fixtures as controls, not production APIs.

Measure three independent rounds (reverse group order in second round)
of the six intact lookup groups. For each group compare direct cold read
from already-loaded bytes to durable cold setup/admission/publication,
and three repeated direct reads to three durable exact replays. Capture
wall and process CPU including child-process CPU, not network retrieval.
Both produce the same exact projection and source identity in the
admitted, unchanged snapshot domain; independently inspect the durable
receipt. Keep setup and publication costs separate. Gate: all direct
and durable correctness checks pass, median paired direct CPU at least
10% lower for cold and repeated reads in each round. Report absolute
costs; do not infer that direct reads replace durable actions, concurrent
revocation or recovery. No new model inference, no production effects,
no energy claims. 120 seconds for this bounded local CI experiment.
