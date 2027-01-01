# X652 — independent source admission for an exact public lookup

Transfer X651's trusted-anchor assumption to a real read-only contract,
using all three public SPDX catalog revisions pinned **before** retrieval
in [X568](spdx-compiled-worker-protocol.md) and the independently
recorded SHA256 in [X568 metrics](../runs/X568-dev-001/metrics.json).
Obtain raw bytes from the upstream immutable commit paths; no source
redistribution. Trust the earlier independently acquired pin, not the
input's claimed checksum. This is not license advice or proof of
publisher identity.

Use all three revisions and the lexicographically first eight identifiers
in each catalog. Compare an anchored local SQLite worker to a worker
that self-pins the admitted bytes. Per query use fresh scope/DB: intact,
coherent selected-row name change before admission, coherent unrelated-row
name change before admission (same answer), harmless JSON reserialization
before admission (same answer), source change after admission, read grant
revocation after admission, and mismatched proposed projection. Both arms
must check the current source digest and grant within BEGIN IMMEDIATE,
then atomically publish source identity, query, answer and grant. Verify
original projection using SQLite json_each independently of the Python
dictionary parser; store only aggregate counts and digests.

Six gates: all three byte pins/size and row counts match; 24 intact
publications per arm with independent projection matching; 72
pre-admission modifications accepted by self-pin, all held by anchored
arm (48 equal-answer); both arms hold 72 post-admission or projection
invalid cases; exact retries keep a single complete certificate; repeat
with reverse query/case order and match canonical receipt digest.
Bound wall <= 120 s per replay; measure total CPU and wall, no speed
claim. Offline synthetic alterations of real public bytes, no external
actions, Rust proof, distributed trust, authorization or energy claim.
