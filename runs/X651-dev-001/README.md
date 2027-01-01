# X651: formal admission and provenance publication boundary

[Protocol](../../docs/formal-provenance-boundary.md) | [TLA+ model](../../formal/X651/Provenance.tla) | [Receipt](receipt.json)

All seven predeclared checks passed using the same pinned official TLC artifact as X638 (SHA256 in receipt).

| Case | Generated | Distinct | Remaining | Exit | Invariant |
|---|---:|---:|---:|---:|---|
| [good2](good2.log) | 110 | 52 | 0 | 0 | Pass |
| [good3](good3.log) | 116 | 54 | 0 | 0 | Pass |
| [noanchor](noanchor.log) | 71 | 40 | 11 | 12 | NoUntrustedRelease |
| [projection](projection.log) | 62 | 35 | 14 | 12 | NoSourceSubstitution |
| [nosource](nosource.log) | 98 | 35 | 11 | 12 | NoSourceSubstitution |
| [nogrant](nogrant.log) | 70 | 30 | 6 | 12 | NoRevokedRelease |
| [partial](partial.log) | 35 | 23 | 11 | 12 | AtomicCertificate |

The decisive counterexample reaches an internally consistent but externally wrong certificate: coherent source and projection alteration **before** admission, then admit, begin, commit. An admission-time hash accepts altered bytes if there is no independently trusted anchor. With the anchor, mutable source or read grant still needs to be fenced from validation through publication; a crash must not expose a bare publication without its certificate. The projection-only arm has equal aggregate values throughout. Historical certification is distinct from present authorization.

Both good models exhaust their tiny abstraction, with one immutable request and at most one successful replay. These are bounded model checks, not a proof of Rust/SQLite correspondence or distributed correctness. The joint lock is abstract and the source identity is a trusted symbolic original value; no real external authenticity, monotone grant renewal, repeated revisions, liveness, or disk semantics proved. Actual X650 only pins the at-admission source, not an independently published manifest. The next concrete implementation should use independently pinned public source bytes and reject coherent changes prior to admission.

Wall time 7.840s for seven TLC runs. Two initial implementation attempts did not reach state checking: [parse error](../X651-parse-failure/good2.log) at a malformed comment and [mixed-type equality error](../X651-type-failure/good2.log). Both frozen failures and corrections are preserved, with no protocol change. Final successful model uses homogeneous string IDs in place of numeric labels. No model inference, private data, external action or power measurement.
