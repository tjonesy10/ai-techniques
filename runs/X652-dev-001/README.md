# X652: independent real source admission

[Protocol](../../docs/independent-source-anchor.md) | [Implementation](../../tools/x652_independent_anchor.py) | [Receipt](receipt.json)

All three independently recorded X568 Git blob identities, SHA256, sizes
and row counts matched fresh bytes from immutable upstream commit URLs.
Each replay ran 336 cases (168 per arm), with 24 intact queries per
arm; independent SQLite JSON extraction agreed with each intact answer.
Both arms accepted all intact cases, rejected all 72 post-admission
invalid cases, and replayed successful certificates without duplicates.

| Pre-admission alteration | Self-pin accepted | Independent pin held |
|---|---:|---:|
| Selected row changed | 24 | 24 |
| Unrelated row changed, answer unchanged | 24 | 24 |
| JSON reserialized, answer unchanged | 24 | 24 |

Every pre-admission control is a deliberately modified local copy of a
real catalog; the reserialization is not malicious, but has a different
byte identity. Thus byte provenance is stricter than semantic equality.
The self-pin baseline publishes internally consistent certificates for
all 72 altered inputs (24 wrong answers against the original; 48 equal
answers with wrong byte identity). The independent-pin arm holds all 72.
The two run orders produce the same canonical hash. CPU 6.305/5.941 s;
wall 6.311/5.946 s, all six gates pass. Each replay uses in-memory SQLite,
not a persistent database or concurrent process; retries exercise exact
certificate equality only. This demonstrates concrete admission using
a separately established pin, not signing, external authenticity,
malicious DB writers or an operational license decision.

Reproduce: retrieve the three `json/licenses.json` blobs from the
[SPDX repository](https://github.com/spdx/license-list-data) at exact
commits in the protocol, save as version-named JSON files, then
`python3 -m tools.x652_independent_anchor /tmp/x652-assets receipt.json`.
No source bytes redistributed. Next integrate the manifest into the
compiled Rust/SQLite worker's admission and crash/interleaving suite;
the standalone Python check is not a Rust refinement claim.
