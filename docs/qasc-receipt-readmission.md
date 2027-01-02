# X673: readmit exact X672 cohort after serialization defect

X672's persisted verifier rejected the integer-key group histogram
after JSON loading. Its diagnostic established byte-identical
regeneration. Preserve the original HOLD and implementation unchanged.
Bind this correction to X672 manifest SHA-256
0bae65484b56c598be6dabbe979cc645357ef9077ae956d9ff3c46a730514ffb
(192230 bytes) and generator SHA-256
b6073777cc0f64b44475e0820fb1344190975d391a744f141713e7a38e83ba82.
Neither source selection nor prompt generation changes.

Strict wire JSON rejects duplicate keys and non-finite numeric constants.
Compare the committed manifest bytes and exact regenerated JSON bytes;
then compare canonical decoded wire objects, normalizing the regenerated
integer-key histogram through serialization, not arbitrary key coercion.
A type-aware canonical JSON comparison rejects boolean/integer mixes,
missing/extra keys, mutated counts, changed prompt hashes and cohort
swaps. Two distinct checks: exact original file hash and complete
reconstructed wire equality. The latter is tested without relying
on a hash mismatch. Run fixed corruptions on copies only; no raw
source text, labels, or model calls. No selection or retuning.

Gate: pinned manifest/generator and source bytes, identical regenerated
bytes and wire object, 12+48 unchanged cohort members, 480 unique
prompt hashes, all six corruptions rejected by the structural check
and exact hash guard (duplicate key, nonfinite, type confusion, count,
prompt hash, cohort swap). Test disk round trip and malformed input.
120 wall/90 CPU s per stage, zero paid compute. If passes, admit only
the original unchanged X672 manifest for subsequent registered inference.
